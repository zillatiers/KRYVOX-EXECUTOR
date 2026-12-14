// KRYVOXAuth — presentation-level neutralizer for the key-gate view controller.
//
// The engine builds its key UI at runtime: objc_allocateClassPair("BAT",
// superclass UIViewController), then class_addMethod() for each selector.
// The gate is shown with -[UIViewController presentViewController:animated:
// completion:] from inside the engine's app-lifecycle observer.
//
// This dylib runs from __DATA,__mod_init_func before UIApplicationMain and:
//   1. replaces every method of AppLifecycleObserver with a no-op, so the
//      periodic "is the key valid" path never fires;
//   2. swaps -[UIViewController presentViewController:animated:completion:]
//      for a wrapper that drops any presentation of the BAT gate class and
//      invokes the caller's completion block so the call site continues as
//      if the gate had been shown.
//
// Everything else (Roblox UI, the engine's execution surface) is untouched.

#![no_std]
#![allow(non_snake_case, non_camel_case_types)]

use core::ffi::{c_char, c_void};
use core::panic::PanicInfo;
use core::ptr::null_mut;
use core::sync::atomic::{AtomicBool, AtomicPtr, Ordering};

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    loop {}
}

type PresentFn = extern "C" fn(*mut c_void, *mut c_void, *mut c_void, usize, *mut c_void);

extern "C" {
    fn objc_getClass(name: *const c_char) -> *mut c_void;
    fn sel_registerName(name: *const c_char) -> *mut c_void;
    fn class_getInstanceMethod(cls: *mut c_void, sel: *mut c_void) -> *mut c_void;
    fn method_getImplementation(m: *mut c_void) -> *mut c_void;
    fn method_setImplementation(m: *mut c_void, imp: *mut c_void) -> *mut c_void;
    fn object_getClassName(obj: *mut c_void) -> *const c_char;
    fn class_copyMethodList(cls: *mut c_void, out: *mut u32) -> *mut *mut c_void;
    fn objc_msgSend();
}

static ORIG_PRESENT: AtomicPtr<c_void> = AtomicPtr::new(null_mut());
static OBSERVER_NOPPED: AtomicBool = AtomicBool::new(false);

const GATE_CLASS: &[u8] = b"BAT\0";
const OBSERVER_CLASS: &[u8] = b"AppLifecycleObserver\0";
const PRESENT_SEL: &[u8] = b"presentViewController:animated:completion:\0";
const KIND_SEL: &[u8] = b"isKindOfClass:\0";

fn cstr_eq(a: *const c_char, b: &[u8]) -> bool {
    if a.is_null() {
        return false;
    }
    unsafe {
        let mut i = 0usize;
        loop {
            let ca = *a.add(i) as u8;
            let cb = if i < b.len() { b[i] } else { 0 };
            if ca != cb {
                return false;
            }
            if ca == 0 {
                return true;
            }
            i += 1;
        }
    }
}

/// True for the runtime gate controller, whether or not the class already
/// exists in the objc runtime when this runs.
fn is_gate(vc: *mut c_void) -> bool {
    unsafe {
        if cstr_eq(object_getClassName(vc), GATE_CLASS) {
            return true;
        }
        let cls = objc_getClass(GATE_CLASS.as_ptr() as *const c_char);
        if cls.is_null() {
            return false;
        }
        let msg: extern "C" fn(*mut c_void, *mut c_void, *mut c_void) -> u8 =
            core::mem::transmute(objc_msgSend as *const ());
        let sel = sel_registerName(KIND_SEL.as_ptr() as *const c_char);
        msg(vc, sel, cls) != 0
    }
}

extern "C" fn noop() {}

/// Replace every method on AppLifecycleObserver with a no-op. The class is
/// registered by the engine's constructors; when this runs before them the
/// helper is retried from the presentation hook, which always runs later.
fn silence_observer() {
    if OBSERVER_NOPPED.load(Ordering::Relaxed) {
        return;
    }
    unsafe {
        let cls = objc_getClass(OBSERVER_CLASS.as_ptr() as *const c_char);
        if cls.is_null() {
            return;
        }
        let mut count: u32 = 0;
        let methods = class_copyMethodList(cls, &mut count);
        if methods.is_null() {
            return;
        }
        let target = noop as usize as *mut c_void;
        for i in 0..count as usize {
            let m = *methods.add(i);
            if !m.is_null() {
                method_setImplementation(m, target);
            }
        }
        OBSERVER_NOPPED.store(true, Ordering::Relaxed);
    }
}

/// A completion block on arm64 has its invoke pointer at +16; calling it
/// keeps the presenter's continuation running after we drop the gate.
fn call_block(block: *mut c_void) {
    if block.is_null() {
        return;
    }
    unsafe {
        let invoke = *((block as *const usize).add(2));
        if invoke == 0 {
            return;
        }
        let f: extern "C" fn(*mut c_void) = core::mem::transmute(invoke);
        f(block);
    }
}

extern "C" fn kvx_present(
    this: *mut c_void,
    cmd: *mut c_void,
    vc: *mut c_void,
    animated: usize,
    completion: *mut c_void,
) {
    silence_observer();
    if !vc.is_null() && is_gate(vc) {
        call_block(completion);
        return;
    }
    let orig = ORIG_PRESENT.load(Ordering::SeqCst);
    if orig.is_null() {
        return;
    }
    let f: PresentFn = unsafe { core::mem::transmute(orig) };
    f(this, cmd, vc, animated, completion);
}

fn install() {
    silence_observer();
    unsafe {
        let cls = objc_getClass(b"UIViewController\0".as_ptr() as *const c_char);
        if cls.is_null() {
            return;
        }
        let sel = sel_registerName(PRESENT_SEL.as_ptr() as *const c_char);
        let m = class_getInstanceMethod(cls, sel);
        if m.is_null() {
            return;
        }
        let orig = method_getImplementation(m);
        if orig.is_null() || orig == kvx_present as usize as *mut c_void {
            return;
        }
        ORIG_PRESENT.store(orig, Ordering::SeqCst);
        method_setImplementation(m, kvx_present as usize as *mut c_void);
    }
}

extern "C" fn boot() {
    install();
}

#[used]
#[link_section = "__DATA,__mod_init_func"]
static INIT: extern "C" fn() = boot;
