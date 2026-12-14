# KRYVOXAuth — build recipe (Windows, no Xcode)

`KRYVOXAuth.dylib` is a `no_std` Rust cdylib cross-compiled to
`aarch64-apple-ios` with `rustc` + `rust-lld`. The three `.tbd` files in
`sdk/` are minimal stubs so the linker can resolve `-lSystem -lc -lm` without
an iPhoneOS SDK on disk.

Prerequisites: `rustup target add aarch64-apple-ios`.

`.cargo/config.toml` (absolute paths — substitute yours):

```toml
[target.aarch64-apple-ios]
linker = "rust-lld"
rustflags = [
  "-C", "link-arg=-L<abs path>/kryvox/auth/sdk",
  "-C", "link-arg=-undefined",
  "-C", "link-arg=dynamic_lookup",
  "-C", "link-arg=-install_name",
  "-C", "link-arg=@executable_path/KRYVOXAuth.dylib",
  "-C", "link-arg=-no_fixup_chains",
  "-C", "link-arg=-platform_version",
  "-C", "link-arg=ios",
  "-C", "link-arg=14.0",
  "-C", "link-arg=14.0",
]
```

Notes:
- `-L` must be an absolute path; the lld driver does not resolve it relative to
  the crate.
- `-no_fixup_chains` makes lld emit a classic `__DATA_CONST,__mod_init_func`
  constructor table (what `KRYVOXAuth` relies on). Without it lld emits
  `__TEXT,__init_offsets` instead.
- `xcrun --sdk iphoneos --show-sdk-path` warns during build; harmless.
- `cargo build --release --target aarch64-apple-ios` →
  `target/aarch64-apple-ios/release/libkryvoxauth.dylib`; copy it over
  `KRYVOXAuth.dylib`.

Output check: thin `MH_DYLIB` (filetype 6), cputype `0x0100000c` (arm64),
`LC_ID_DYLIB` = `@executable_path/KRYVOXAuth.dylib`, 66,176 bytes,
sha256 `f04424cef162be06f5b5442db1e41eac489ff0641902a9b96117244cf9a0e2d7`.
