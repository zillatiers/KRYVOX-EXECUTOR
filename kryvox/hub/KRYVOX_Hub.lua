--[[
    KRYVOX HUB  ·  v1.0
    Companion UI for the KRYVOX executor build. Runs inside Delta / any
    iOS Luau executor and paints a self-contained dashboard: script library,
    editor, live console, theme controls.

    Load once:  paste this file into the executor and hit Execute.
    Auto-load:  paste it into the executor's Auto-Execute field.

    Everything is code-drawn — no rbxassetid dependencies, nothing fetched
    at runtime, so it renders identically on iPad portrait / landscape.
]]

if getgenv then
    local ok, prev = pcall(getgenv)
    if ok and type(prev) == "table" and prev.KRYVOX_HUB then
        local old = prev.KRYVOX_HUB
        if typeof(old) == "Instance" then pcall(function() old:Destroy() end) end
    end
end

local Players           = game:GetService("Players")
local TweenService      = game:GetService("TweenService")
local UserInputService  = game:GetService("UserInputService")
local RunService        = game:GetService("RunService")
local GuiService        = game:GetService("GuiService")
local LocalPlayer       = Players.LocalPlayer

local function safe(fn, fallback)
    local ok, v = pcall(fn)
    if ok then return v end
    return fallback
end

local function env()
    return safe(function() return getfenv(0) end, {}) or {}
end

local E = env()
local has = function(n) return type(E[n]) == "function" end

-- ------------------------------------------------------------------ theme --

local Theme = {
    void     = Color3.fromRGB(5, 6, 12),
    ink      = Color3.fromRGB(12, 14, 26),
    panel    = Color3.fromRGB(17, 19, 34),
    panel2   = Color3.fromRGB(22, 25, 44),
    line     = Color3.fromRGB(40, 45, 72),
    text     = Color3.fromRGB(238, 243, 255),
    dim      = Color3.fromRGB(132, 143, 174),
    cyan     = Color3.fromRGB(0, 229, 255),
    violet   = Color3.fromRGB(123, 92, 255),
    magenta  = Color3.fromRGB(255, 45, 142),
    mint     = Color3.fromRGB(36, 240, 200),
    amber    = Color3.fromRGB(255, 196, 92),
    red      = Color3.fromRGB(255, 92, 112),
    Font     = Enum.Font.Gotham,
    FontBold = Enum.Font.GothamBold,
    FontMono = Enum.Font.Code,
}

local Accent = Theme.cyan

-- ------------------------------------------------------------------ parent --

local host = safe(function()
    if has("gethui") then
        local h = E.gethui()
        if typeof(h) == "Instance" then return h end
    end
    return nil
end)

if not host then
    host = safe(function() return game:GetService("CoreGui") end)
end
if not host then
    host = LocalPlayer:FindFirstChildOfClass("PlayerGui")
        or Instance.new("PlayerGui", LocalPlayer)
end

-- ------------------------------------------------------------------ helpers --

local function new(class, props, parent)
    local inst = Instance.new(class)
    for k, v in pairs(props or {}) do inst[k] = v end
    if parent then inst.Parent = parent end
    return inst
end

local function corner(inst, px)
    return new("UICorner", { CornerRadius = UDim.new(0, px) }, inst)
end

local function stroke(inst, color, thickness, transparency)
    return new("UIStroke", {
        Color = color or Theme.line,
        Thickness = thickness or 1,
        Transparency = transparency or 0.25,
        ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
    }, inst)
end

local function grad(inst, from, to, rotation, transparency)
    return new("UIGradient", {
        Color = ColorSequence.new(from, to),
        Rotation = rotation or 0,
        Transparency = transparency,
    }, inst)
end

local function pad(inst, all, top, right, bottom, left)
    return new("UIPadding", {
        PaddingTop = UDim.new(0, top or all or 0),
        PaddingRight = UDim.new(0, right or all or 0),
        PaddingBottom = UDim.new(0, bottom or all or 0),
        PaddingLeft = UDim.new(0, left or all or 0),
    }, inst)
end

local function text(parent, props)
    local defaults = {
        BackgroundTransparency = 1,
        Font = Theme.Font,
        TextColor3 = Theme.text,
        TextXAlignment = Enum.TextXAlignment.Left,
        TextYAlignment = Enum.TextYAlignment.Center,
        TextSize = 14,
        RichText = false,
    }
    for k, v in pairs(props) do defaults[k] = v end
    return new("TextLabel", defaults, parent)
end

local function button(parent, props)
    local defaults = {
        BackgroundColor3 = Theme.panel2,
        AutoButtonColor = false,
        BorderSizePixel = 0,
        Font = Theme.FontBold,
        TextColor3 = Theme.text,
        TextSize = 14,
        Text = "",
    }
    for k, v in pairs(props) do defaults[k] = v end
    local b = new("TextButton", defaults, parent)
    corner(b, 10)
    return b
end

local function circle(inst)
    return corner(inst, 999)
end

-- ------------------------------------------------------------------ root ----

local gui = new("ScreenGui", {
    Name = "KRYVOX_HUB",
    ResetOnSpawn = false,
    IgnoreGuiInset = true,
    ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
    DisplayOrder = 10,
}, host)

if getgenv then pcall(function() getgenv().KRYVOX_HUB = gui end) end

local screenW = 900
local screenH = 560

local shell = new("Frame", {
    Name = "Shell",
    BackgroundColor3 = Theme.ink,
    BorderSizePixel = 0,
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.fromScale(0.5, 0.5),
    Size = UDim2.fromOffset(screenW, screenH),
    ClipsDescendants = false,
}, gui)
corner(shell, 18)
stroke(shell, Theme.line, 1, 0.1)

-- dark glass over the plate
local plate = new("Frame", {
    BackgroundColor3 = Theme.void,
    Size = UDim2.fromScale(1, 1),
    BorderSizePixel = 0,
    ZIndex = 1,
}, shell)
corner(plate, 18)
grad(plate, Theme.void, Theme.ink, 90)

local glowTop = new("Frame", {
    BackgroundColor3 = Accent,
    BackgroundTransparency = 0.82,
    Size = UDim2.new(1, -40, 0, 2),
    Position = UDim2.new(0, 20, 0, 0),
    BorderSizePixel = 0,
    ZIndex = 2,
}, shell)
grad(glowTop, Accent, Theme.violet, 0,
     NumberSequence.new({
         NumberSequenceKeypoint.new(0, 1),
         NumberSequenceKeypoint.new(0.5, 0.1),
         NumberSequenceKeypoint.new(1, 1),
     }))

-- ------------------------------------------------------------------ titlebar

local titlebar = new("Frame", {
    BackgroundTransparency = 1,
    Size = UDim2.new(1, 0, 0, 58),
    ZIndex = 3,
}, shell)
pad(titlebar, nil, 0, 20, 0, 20)

local markWrap = new("Frame", {
    BackgroundColor3 = Theme.void,
    Size = UDim2.fromOffset(30, 30),
    Position = UDim2.new(0, 0, 0.5, -15),
    BorderSizePixel = 0,
    ZIndex = 4,
}, titlebar)
corner(markWrap, 8)
stroke(markWrap, Accent, 1, 0.35)

-- K mark drawn from two strokes
local stem = new("Frame", {
    BackgroundColor3 = Accent,
    BorderSizePixel = 0,
    Size = UDim2.new(0, 3, 0, 16),
    Position = UDim2.new(0, 9, 0.5, -8),
    ZIndex = 5,
}, markWrap)
local armA = new("Frame", {
    BackgroundColor3 = Theme.text,
    BorderSizePixel = 0,
    Size = UDim2.new(0, 3, 0, 9),
    Position = UDim2.new(0, 14, 0, 7),
    Rotation = -38,
    ZIndex = 5,
}, markWrap)
local armB = new("Frame", {
    BackgroundColor3 = Theme.magenta,
    BorderSizePixel = 0,
    Size = UDim2.new(0, 3, 0, 9),
    Position = UDim2.new(0, 14, 0, 15),
    Rotation = 38,
    ZIndex = 5,
}, markWrap)

local wordmark = text(titlebar, {
    Text = "KRYVOX",
    Font = Theme.FontBold,
    TextSize = 19,
    TextColor3 = Theme.text,
    Position = UDim2.new(0, 42, 0, 6),
    Size = UDim2.fromOffset(140, 20),
    ZIndex = 4,
})
grad(wordmark, Theme.text, Color3.fromRGB(160, 214, 255), 0)

text(titlebar, {
    Text = "executor shell",
    TextSize = 10,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 42, 0, 30),
    Size = UDim2.fromOffset(140, 12),
    ZIndex = 4,
})

local chip = new("Frame", {
    BackgroundColor3 = Theme.panel,
    Size = UDim2.fromOffset(96, 24),
    Position = UDim2.new(0, 190, 0.5, -12),
    BorderSizePixel = 0,
    ZIndex = 4,
}, titlebar)
corner(chip, 12)
stroke(chip, Theme.line, 1, 0.3)
new("Frame", {
    BackgroundColor3 = Theme.mint,
    Size = UDim2.fromOffset(6, 6),
    Position = UDim2.new(0, 10, 0.5, -3),
    BorderSizePixel = 0,
    ZIndex = 5,
}, chip)
circle(chip:FindFirstChildOfClass("Frame"))
text(chip, {
    Text = "CONNECTED",
    TextSize = 9,
    TextColor3 = Theme.mint,
    Font = Theme.FontBold,
    Position = UDim2.new(0, 22, 0, 0),
    Size = UDim2.new(1, -26, 1, 0),
    ZIndex = 5,
})

local closeBtn = button(titlebar, {
    Text = "×",
    TextSize = 22,
    TextColor3 = Theme.dim,
    BackgroundColor3 = Theme.panel,
    Size = UDim2.fromOffset(30, 30),
    Position = UDim2.new(1, -30, 0.5, -15),
    ZIndex = 4,
})
corner(closeBtn, 8)

-- ------------------------------------------------------------------ sidebar

local sidebar = new("Frame", {
    BackgroundTransparency = 1,
    Size = UDim2.new(0, 168, 1, -94),
    Position = UDim2.new(0, 18, 0, 66),
    ZIndex = 3,
}, shell)

local NAV = {
    { id = "home",     label = "Home",     icon = "К" },
    { id = "scripts",  label = "Scripts",  icon = "S" },
    { id = "console",  label = "Console",  icon = ">" },
    { id = "settings", label = "Settings", icon = "G" },
}

local pages = {}
local navButtons = {}
local current = "home"

local function setActive(id)
    current = id
    for k, v in pairs(navButtons) do
        local on = (k == id)
        v.active = on
        TweenService:Create(v.frame, TweenInfo.new(0.16), {
            BackgroundColor3 = on and Theme.panel2 or Theme.panel,
            BackgroundTransparency = on and 0 or 0.45,
        }):Play()
        TweenService:Create(v.bar, TweenInfo.new(0.16), {
            BackgroundTransparency = on and 0 or 1,
        }):Play()
        v.label.TextColor3 = on and Theme.text or Theme.dim
    end
    for k, p in pairs(pages) do
        p.Visible = (k == id)
    end
end

for i, item in ipairs(NAV) do
    local f = button(sidebar, {
        Text = "",
        Size = UDim2.new(1, 0, 0, 42),
        Position = UDim2.new(0, 0, 0, (i - 1) * 50),
        BackgroundColor3 = Theme.panel,
        BackgroundTransparency = 0.45,
    })
    corner(f, 10)

    local bar = new("Frame", {
        BackgroundColor3 = Accent,
        Size = UDim2.new(0, 3, 0, 18),
        Position = UDim2.new(0, 0, 0.5, -9),
        BorderSizePixel = 0,
        BackgroundTransparency = 1,
    }, f)
    corner(bar, 3)

    local icon = text(f, {
        Text = item.icon,
        Font = Theme.FontBold,
        TextSize = 13,
        TextColor3 = Theme.dim,
        Position = UDim2.new(0, 14, 0, 0),
        Size = UDim2.fromOffset(24, 42),
        TextXAlignment = Enum.TextXAlignment.Center,
    })
    local label = text(f, {
        Text = item.label,
        TextSize = 13,
        TextColor3 = Theme.dim,
        Position = UDim2.new(0, 40, 0, 0),
        Size = UDim2.new(1, -44, 1, 0),
    })

    navButtons[item.id] = { frame = f, bar = bar, label = label, active = false }
    f.MouseButton1Click:Connect(function() setActive(item.id) end)
end

-- version plate pinned bottom of sidebar
local plateBox = new("Frame", {
    BackgroundTransparency = 1,
    Size = UDim2.new(1, 0, 0, 40),
    Position = UDim2.new(0, 0, 1, -40),
}, sidebar)
stroke(plateBox, Theme.line, 1, 0.45)
corner(plateBox, 10)
text(plateBox, {
    Text = "KRYVOX 1.0",
    TextSize = 11,
    Font = Theme.FontBold,
    Position = UDim2.new(0, 12, 0, 6),
    Size = UDim2.new(1, -24, 0, 14),
})
text(plateBox, {
    Text = "iPad · build 2.748",
    TextSize = 9,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 12, 0, 22),
    Size = UDim2.new(1, -24, 0, 12),
})

-- ------------------------------------------------------------------ content

local content = new("Frame", {
    BackgroundTransparency = 1,
    Size = UDim2.new(1, -212, 1, -96),
    Position = UDim2.new(0, 194, 0, 66),
    ZIndex = 3,
}, shell)

local function makePage(id)
    local p = new("Frame", {
        Name = id,
        BackgroundTransparency = 1,
        Size = UDim2.fromScale(1, 1),
        Visible = false,
        ZIndex = 3,
    }, content)
    pages[id] = p
    return p
end

-- HOME ---------------------------------------------------------------------

local home = makePage("home")

local hero = new("Frame", {
    BackgroundColor3 = Theme.panel,
    Size = UDim2.new(1, 0, 0, 128),
    BorderSizePixel = 0,
}, home)
corner(hero, 14)
stroke(hero, Theme.line, 1, 0.25)
grad(hero, Theme.panel, Theme.panel2, 20)

local heroLine = new("Frame", {
    BackgroundColor3 = Accent,
    BackgroundTransparency = 0.5,
    Size = UDim2.new(0, 3, 1, -24),
    Position = UDim2.new(0, 14, 0, 12),
    BorderSizePixel = 0,
}, hero)
corner(heroLine, 2)

text(hero, {
    Text = "READY TO INJECT",
    Font = Theme.FontBold,
    TextSize = 17,
    Position = UDim2.new(0, 30, 0, 18),
    Size = UDim2.new(1, -160, 0, 22),
})
text(hero, {
    Text = "Editor buffer executes in the game's Luau state. Errors land in Console.",
    TextSize = 11,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 30, 0, 42),
    Size = UDim2.new(1, -170, 0, 16),
})

local stat1 = text(hero, {
    Text = "--",
    Font = Theme.FontBold,
    TextSize = 13,
    TextColor3 = Theme.mint,
    Position = UDim2.new(0, 30, 0, 68),
    Size = UDim2.new(0, 120, 0, 14),
})
local stat1l = text(hero, {
    Text = "FPS",
    TextSize = 9,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 30, 0, 84),
    Size = UDim2.new(0, 120, 0, 12),
})

local stat2 = text(hero, {
    Text = LocalPlayer.Name or "guest",
    Font = Theme.FontBold,
    TextSize = 13,
    TextColor3 = Theme.text,
    Position = UDim2.new(0, 132, 0, 68),
    Size = UDim2.new(0, 200, 0, 14),
})
local stat2l = text(hero, {
    Text = "ACCOUNT",
    TextSize = 9,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 132, 0, 84),
    Size = UDim2.new(0, 200, 0, 12),
})

local stat3 = text(hero, {
    Text = "LUAU",
    Font = Theme.FontBold,
    TextSize = 13,
    TextColor3 = Accent,
    Position = UDim2.new(0, 340, 0, 68),
    Size = UDim2.new(0, 200, 0, 14),
})
local stat3l = text(hero, {
    Text = "ENGINE",
    TextSize = 9,
    TextColor3 = Theme.dim,
    Position = UDim2.new(0, 340, 0, 84),
    Size = UDim2.new(0, 200, 0, 12),
})

local execBtn = button(hero, {
    Text = "EXECUTE",
    Font = Theme.FontBold,
    TextSize = 14,
    TextColor3 = Theme.void,
    BackgroundColor3 = Accent,
    Size = UDim2.fromOffset(150, 40),
    Position = UDim2.new(1, -168, 0, 20),
})
corner(execBtn, 10)

local clearBtn = button(hero, {
    Text = "CLEAR",
    TextSize = 11,
    TextColor3 = Theme.dim,
    BackgroundColor3 = Theme.void,
    Size = UDim2.fromOffset(150, 28),
    Position = UDim2.new(1, -168, 0, 68),
})
corner(clearBtn, 8)
stroke(clearBtn, Theme.line, 1, 0.4)

-- editor ------------------------------------------------------------------

local editorCard = new("Frame", {
    BackgroundColor3 = Theme.void,
    Size = UDim2.new(1, 0, 1, -142),
    Position = UDim2.new(0, 0, 0, 142),
    BorderSizePixel = 0,
}, home)
corner(editorCard, 14)
stroke(editorCard, Theme.line, 1, 0.35)

local editorBar = new("Frame", {
    BackgroundTransparency = 1,
    Size = UDim2.new(1, 0, 0, 34),
}, editorCard)
pad(editorBar, nil, 0, 12, 0, 12)
text(editorBar, {
    Text = "EDITOR  ·  buffer",
    TextSize = 10,
    Font = Theme.FontBold,
    TextColor3 = Theme.dim,
    Size = UDim2.new(1, -80, 1, 0),
})

local lineNo = text(editorBar, {
    Text = "1",
    TextSize = 10,
    Font = Theme.FontMono,
    TextColor3 = Theme.dim,
    TextXAlignment = Enum.TextXAlignment.Right,
    Size = UDim2.fromOffset(40, 34),
    Position = UDim2.new(1, -52, 0, 0),
})

local box = new("TextBox", {
    BackgroundTransparency = 1,
    Font = Theme.FontMono,
    TextSize = 13,
    TextColor3 = Theme.text,
    Position = UDim2.new(0, 14, 0, 38),
    Size = UDim2.new(1, -28, 1, -46),
    TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Top,
    ClearTextOnFocus = false,
    MultiLine = true,
    PlaceholderText = "-- KRYVOX buffer  ·  paste Lua here",
    PlaceholderColor3 = Theme.dim,
    Text = "",
    ZIndex = 4,
}, editorCard)

local function refreshLine()
    local n = 1
    for _ in string.gmatch(box.Text, "\n") do n += 1 end
    lineNo.Text = tostring(n)
end
box:GetPropertyChangedSignal("Text"):Connect(refreshLine)

-- SCRIPTS ------------------------------------------------------------------

local scripts = makePage("scripts")

local scriptList = {
    {
        name = "Fullbright",
        blurb = "Kill ambient fog and light the map evenly.",
        src = [[
local L = game:GetService("Lighting")
L.Brightness = 3
L.ClockTime = 14
L.FogEnd = 1e6
L.GlobalShadows = false
L.OutdoorAmbient = Color3.fromRGB(190,190,205)
L.Ambient = Color3.fromRGB(140,140,160)
print("[KVX] fullbright on")
]],
    },
    {
        name = "Anti-AFK",
        blurb = "Keeps the session alive while idle.",
        src = [[
local VU = game:GetService("VirtualUser")
local LP = game:GetService("Players").LocalPlayer
LP.Idled:Connect(function()
    VU:CaptureController()
    VU:ClickButton2(Vector2.new())
end)
print("[KVX] anti-afk armed")
]],
    },
    {
        name = "Rejoin",
        blurb = "Reconnects to the current place.",
        src = [[
local TS = game:GetService("TeleportService")
local place = game.PlaceId
local job = game.JobId
TS:TeleportToPlaceInstance(place, job, game:GetService("Players").LocalPlayer)
]],
    },
    {
        name = "Walkspeed",
        blurb = "Pin your humanoid walk speed.",
        src = [[
local LP = game:GetService("Players").LocalPlayer
local function set(v)
    local ch = LP.Character or LP.CharacterAdded:Wait()
    local hum = ch:WaitForChild("Humanoid")
    hum.WalkSpeed = v
end
set(24)
print("[KVX] walkspeed 24")
]],
    },
    {
        name = "ESP highlight",
        blurb = "Tag every player with a neon outline.",
        src = [[
local Players = game:GetService("Players")
for _, p in ipairs(Players:GetPlayers()) do
    if p ~= Players.LocalPlayer and p.Character then
        local h = Instance.new("Highlight")
        h.FillColor = Color3.fromRGB(0, 229, 255)
        h.FillTransparency = 0.72
        h.OutlineColor = Color3.fromRGB(255, 45, 142)
        h.Parent = p.Character
    end
end
print("[KVX] highlights applied")
]],
    },
    {
        name = "FPS unlocker",
        blurb = "Raise the client frame cap where supported.",
        src = [[
if setfpscap then
    setfpscap(240)
    print("[KVX] fps cap 240")
else
    warn("[KVX] setfpscap not exposed")
end
]],
    },
}

local scriptScroll = new("ScrollingFrame", {
    BackgroundTransparency = 1,
    Size = UDim2.fromScale(1, 1),
    CanvasSize = UDim2.new(),
    AutomaticCanvasSize = Enum.AutomaticSize.Y,
    ScrollBarThickness = 4,
    ScrollBarImageColor3 = Accent,
    ScrollBarImageTransparency = 0.4,
    BorderSizePixel = 0,
}, scripts)
new("UIListLayout", {
    Padding = UDim.new(0, 10),
    SortOrder = Enum.SortOrder.LayoutOrder,
}, scriptScroll)

for i, s in ipairs(scriptList) do
    local card = new("Frame", {
        BackgroundColor3 = Theme.panel,
        Size = UDim2.new(1, -10, 0, 74),
        BorderSizePixel = 0,
        LayoutOrder = i,
    }, scriptScroll)
    corner(card, 12)
    stroke(card, Theme.line, 1, 0.35)

    text(card, {
        Text = s.name,
        Font = Theme.FontBold,
        TextSize = 14,
        Position = UDim2.new(0, 16, 0, 12),
        Size = UDim2.new(1, -140, 0, 18),
    })
    text(card, {
        Text = s.blurb,
        TextSize = 11,
        TextColor3 = Theme.dim,
        Position = UDim2.new(0, 16, 0, 32),
        Size = UDim2.new(1, -140, 0, 16),
    })

    local loadBtn = button(card, {
        Text = "LOAD",
        TextSize = 11,
        TextColor3 = Theme.text,
        BackgroundColor3 = Theme.panel2,
        Size = UDim2.fromOffset(64, 26),
        Position = UDim2.new(1, -78, 0.5, -13),
    })
    corner(loadBtn, 8)
    stroke(loadBtn, Theme.line, 1, 0.3)
    loadBtn.MouseButton1Click:Connect(function()
        box.Text = s.src
        setActive("home")
    end)

    local runBtn = button(card, {
        Text = "RUN",
        TextSize = 11,
        TextColor3 = Theme.void,
        BackgroundColor3 = Accent,
        Size = UDim2.fromOffset(52, 26),
        Position = UDim2.new(1, -146, 0.5, -13),
    })
    corner(runBtn, 8)
    runBtn.MouseButton1Click:Connect(function()
        box.Text = s.src
        -- forward declared; assigned after execute is defined
        if _G._kvx_run then _G._kvx_run() end
    end)
end

-- CONSOLE ------------------------------------------------------------------

local consolePage = makePage("console")

local logScroll = new("ScrollingFrame", {
    BackgroundColor3 = Theme.void,
    BorderSizePixel = 0,
    Size = UDim2.fromScale(1, 1),
    CanvasSize = UDim2.new(),
    AutomaticCanvasSize = Enum.AutomaticSize.Y,
    ScrollBarThickness = 4,
    ScrollBarImageColor3 = Accent,
}, consolePage)
corner(logScroll, 12)
stroke(logScroll, Theme.line, 1, 0.35)
pad(logScroll, 12)
new("UIListLayout", {
    Padding = UDim.new(0, 4),
    SortOrder = Enum.SortOrder.LayoutOrder,
}, logScroll)

local logLines = 0

local function out(kind, msg)
    logLines += 1
    local color = Theme.text
    if kind == "err" then color = Theme.red
    elseif kind == "ok" then color = Theme.mint
    elseif kind == "warn" then color = Theme.amber
    elseif kind == "dim" then color = Theme.dim
    end
    text(logScroll, {
        Text = ("[%s] %s"):format(os.date("%H:%M:%S"), tostring(msg)),
        Font = Theme.FontMono,
        TextSize = 11,
        TextColor3 = color,
        Size = UDim2.new(1, -8, 0, 14),
        AutomaticSize = Enum.AutomaticSize.Y,
        TextWrapped = true,
        LayoutOrder = logLines,
    })
    -- scroll to bottom
    task.defer(function()
        logScroll.CanvasPosition = Vector2.new(0, math.max(0, logScroll.AbsoluteCanvasSize.Y))
    end)
end

-- SETTINGS -----------------------------------------------------------------

local settingsPage = makePage("settings")

local function settingRow(parent, order, title, desc)
    local row = new("Frame", {
        BackgroundColor3 = Theme.panel,
        Size = UDim2.new(1, -10, 0, 64),
        BorderSizePixel = 0,
        LayoutOrder = order,
    }, parent)
    corner(row, 12)
    stroke(row, Theme.line, 1, 0.35)
    text(row, {
        Text = title,
        Font = Theme.FontBold,
        TextSize = 13,
        Position = UDim2.new(0, 16, 0, 12),
        Size = UDim2.new(1, -180, 0, 16),
    })
    text(row, {
        Text = desc,
        TextSize = 11,
        TextColor3 = Theme.dim,
        Position = UDim2.new(0, 16, 0, 32),
        Size = UDim2.new(1, -180, 0, 16),
    })
    return row
end

local setScroll = new("ScrollingFrame", {
    BackgroundTransparency = 1,
    Size = UDim2.fromScale(1, 1),
    CanvasSize = UDim2.new(),
    AutomaticCanvasSize = Enum.AutomaticSize.Y,
    ScrollBarThickness = 4,
    ScrollBarImageColor3 = Accent,
}, settingsPage)
new("UIListLayout", {
    Padding = UDim.new(0, 10),
    SortOrder = Enum.SortOrder.LayoutOrder,
}, setScroll)

local alphaRow = settingRow(setScroll, 1, "Backdrop opacity",
    "How heavy the shell sits over the game.")
local alphaBtn = button(alphaRow, {
    Text = "50%",
    TextSize = 11,
    BackgroundColor3 = Theme.panel2,
    Size = UDim2.fromOffset(88, 26),
    Position = UDim2.new(1, -104, 0.5, -13),
})
corner(alphaBtn, 8)
local bgLevels = { 0.5, 0.25, 0.0 }
local bgIndex = 1
alphaBtn.MouseButton1Click:Connect(function()
    bgIndex = bgIndex % #bgLevels + 1
    local v = bgLevels[bgIndex]
    alphaBtn.Text = ("%d%%"):format(math.floor(v * 100 + 0.5))
    plate.BackgroundTransparency = v
    shell.BackgroundTransparency = v
end)

local accentRow = settingRow(setScroll, 2, "Accent",
    "Repaints the shell highlights.")
local accentBtn = button(accentRow, {
    Text = "CYCLE",
    TextSize = 11,
    BackgroundColor3 = Theme.panel2,
    Size = UDim2.fromOffset(88, 26),
    Position = UDim2.new(1, -104, 0.5, -13),
})
corner(accentBtn, 8)
local accentCycle = { Theme.cyan, Theme.violet, Theme.magenta, Theme.mint }
local accentIndex = 1
accentBtn.MouseButton1Click:Connect(function()
    accentIndex = accentIndex % #accentCycle + 1
    Accent = accentCycle[accentIndex]
    glowTop.BackgroundColor3 = Accent
    heroLine.BackgroundColor3 = Accent
    execBtn.BackgroundColor3 = Accent
    navButtons[current].bar.BackgroundColor3 = Accent
    for _, b in pairs(navButtons) do b.bar.BackgroundColor3 = Accent end
    logScroll.ScrollBarImageColor3 = Accent
end)

local unloadRow = settingRow(setScroll, 3, "Unload KRYVOX",
    "Destroys this dashboard. Reload to bring it back.")
local unloadBtn = button(unloadRow, {
    Text = "UNLOAD",
    TextSize = 11,
    TextColor3 = Theme.red,
    BackgroundColor3 = Theme.panel2,
    Size = UDim2.fromOffset(88, 26),
    Position = UDim2.new(1, -104, 0.5, -13),
})
corner(unloadBtn, 8)
unloadBtn.MouseButton1Click:Connect(function()
    gui:Destroy()
end)

-- EXECUTION ----------------------------------------------------------------

local function resolveExec()
    local candidates = { "loadstring", "require" }
    for _, n in ipairs(candidates) do
        if has(n) then return E[n] end
    end
    return nil
end

local function run()
    local src = box.Text
    if not src or #src < 1 then
        out("warn", "buffer empty")
        setActive("console")
        return
    end
    out("dim", ("source %d bytes"):format(#src))
    local loader = resolveExec()
    if not loader then
        out("err", "no loadstring in environment")
        setActive("console")
        return
    end
    local chunk, err = loader(src)
    if not chunk then
        out("err", "parse: " .. tostring(err))
        setActive("console")
        return
    end
    local ok, res = pcall(chunk)
    if ok then
        out("ok", res ~= nil and tostring(res) or "executed clean")
    else
        out("err", tostring(res))
    end
    setActive("console")
end

_G._kvx_run = run
execBtn.MouseButton1Click:Connect(run)
clearBtn.MouseButton1Click:Connect(function()
    box.Text = ""
    out("dim", "buffer cleared")
end)

-- live FPS read: sample real frame deltas over a 0.5 s window

task.spawn(function()
    local frames = 0
    local clock = os.clock
    local startT = clock()
    RunService.RenderStepped:Connect(function() frames += 1 end)
    while gui.Parent do
        task.wait(0.5)
        local now = clock()
        local dt = now - startT
        if dt > 0 then
            stat1.Text = tostring(math.floor(frames / dt + 0.5))
        end
        frames, startT = 0, now
    end
end)

-- ------------------------------------------------------------------ window --
-- drag + clamp

local dragging, dragStart, startPos

titlebar.InputBegan:Connect(function(input)
    if input.UserInputType == Enum.UserInputType.MouseButton1
        or input.UserInputType == Enum.UserInputType.Touch then
        dragging = true
        dragStart = input.Position
        startPos = shell.Position
        input.Changed:Connect(function()
            if input.UserInputState == Enum.UserInputState.End then
                dragging = false
            end
        end)
    end
end)

UserInputService.InputChanged:Connect(function(input)
    if not dragging then return end
    if input.UserInputType == Enum.UserInputType.MouseMovement
        or input.UserInputType == Enum.UserInputType.Touch then
        local delta = input.Position - dragStart
        shell.Position = UDim2.new(
            startPos.X.Scale, startPos.X.Offset + delta.X,
            startPos.Y.Scale, startPos.Y.Offset + delta.Y)
    end
end)

-- fit to viewport

local function fit()
    local vp = workspace.CurrentCamera and workspace.CurrentCamera.ViewportSize or Vector2.new(1024, 768)
    local w = math.clamp(vp.X - 44, 640, 1040)
    local h = math.clamp(vp.Y - 44, 460, 620)
    shell.Size = UDim2.fromOffset(w, h)
    -- reflow editor
    editorCard.Size = UDim2.new(1, 0, 1, -142)
end
fit()
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(fit)

-- ------------------------------------------------------------------ boot

setActive("home")
out("ok", "KRYVOX HUB v1.0 online")
out("dim", "executor: " .. (has("identifyexecutor") and tostring(E.identifyexecutor()) or "unknown"))
out("dim", ("viewport: %dx%d"):format(
    math.floor((workspace.CurrentCamera and workspace.CurrentCamera.ViewportSize.X) or 0),
    math.floor((workspace.CurrentCamera and workspace.CurrentCamera.ViewportSize.Y) or 0)))

-- floating relaunch puck (mobile-first: iPad has no RightShift)

local launcher = button(gui, {
    Text = "K",
    Font = Theme.FontBold,
    TextSize = 18,
    TextColor3 = Theme.void,
    BackgroundColor3 = Accent,
    Size = UDim2.fromOffset(46, 46),
    AnchorPoint = Vector2.new(1, 1),
    Position = UDim2.new(1, -18, 1, -18),
    ZIndex = 50,
    Visible = false,
})
corner(launcher, 23)
stroke(launcher, Theme.ink, 2, 0)

local function hideShell()
    TweenService:Create(shell, TweenInfo.new(0.14), {
        Size = UDim2.fromOffset(shell.AbsoluteSize.X, 0),
    }):Play()
    task.delay(0.15, function()
        shell.Visible = false
        launcher.Visible = true
        shell.Size = UDim2.fromOffset(screenW, screenH)
    end)
end

local function showShell()
    launcher.Visible = false
    shell.Visible = true
    TweenService:Create(shell, TweenInfo.new(0.18), {
        Size = UDim2.fromOffset(screenW, screenH),
    }):Play()
end

closeBtn.MouseButton1Click:Connect(hideShell)
launcher.MouseButton1Click:Connect(showShell)

-- desktop bonus: right-shift toggles too
UserInputService.InputBegan:Connect(function(input, gp)
    if gp then return end
    if input.KeyCode == Enum.KeyCode.RightShift then
        if shell.Visible then hideShell() else showShell() end
    end
end)

print("[KRYVOX] hub mounted")
