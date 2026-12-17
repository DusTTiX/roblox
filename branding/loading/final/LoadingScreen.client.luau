--!strict
--[[
	IceBreak loading screen.

	Put this LocalScript in ReplicatedFirst. Upload the PNGs from
	branding/loading/roblox (Creator Hub > Development Items > Images, or the
	Asset Manager in Studio) and paste their ids into CONFIG below.

	The ice cube in the logo cracks at 30 % and 60 % and shatters at 90 %,
	leaving the letter C. In the last stage the word closes up (the C is as
	big as the other letters), so the swap is a quick cross-fade hidden by the
	flash.
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local TweenService = game:GetService("TweenService")

local CONFIG = {
	-- logo stages: 0 %, 30 %, 60 %, 90 % (icebreak-loading-0..3.png)
	stageImages = {
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
	},
	-- flying ice shards (icebreak-shard-1..6.png)
	shardImages = {
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
		"rbxassetid://0",
	},
	thresholds = { 0.30, 0.60, 0.90 },
	loadingText = "Loading",

	-- from branding/loading/layout.json
	logoAspect = 2112 / 461,
	cubeCenter = Vector2.new(0.2116, 0.5276),
	cubeSize = Vector2.new(0.166, 0.7527),

	minDuration = 5, -- seconds: the screen never finishes faster than this
	holdAtEnd = 0.8, -- seconds to admire the C before fading out
	fadeOut = 0.6,
	shardCount = 12,
}

local INK = Color3.fromRGB(20, 16, 42)
local ICE = Color3.fromRGB(127, 208, 255)
local ICE_DEEP = Color3.fromRGB(43, 127, 232)
local SAND = Color3.fromRGB(255, 181, 46)
local SAND_DEEP = Color3.fromRGB(240, 110, 30)

ReplicatedFirst:RemoveDefaultLoadingScreen()

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

------------------------------------------------------------------ UI
local function corner(parent: Instance, radius: UDim)
	local c = Instance.new("UICorner")
	c.CornerRadius = radius
	c.Parent = parent
end

local gui = Instance.new("ScreenGui")
gui.Name = "IceBreakLoading"
gui.IgnoreGuiInset = true
gui.ResetOnSpawn = false
gui.DisplayOrder = 1000
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

-- everything lives in one CanvasGroup so it can fade out as a whole
local root = Instance.new("CanvasGroup")
root.Name = "Root"
root.Size = UDim2.fromScale(1, 1)
root.BackgroundColor3 = Color3.new(1, 1, 1)
root.BorderSizePixel = 0
root.Parent = gui

local bgGradient = Instance.new("UIGradient")
bgGradient.Rotation = 25
bgGradient.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(13, 42, 102)), -- ice
	ColorSequenceKeypoint.new(0.5, Color3.fromRGB(34, 26, 60)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(122, 46, 18)), -- desert
})
bgGradient.Parent = root

-- holder keeps the logo's aspect ratio; shards and flash are placed inside it
local holder = Instance.new("Frame")
holder.Name = "LogoHolder"
holder.AnchorPoint = Vector2.new(0.5, 0.5)
holder.Position = UDim2.fromScale(0.5, 0.42)
holder.Size = UDim2.fromScale(0.7, 0.7)
holder.BackgroundTransparency = 1
holder.Parent = root

local aspect = Instance.new("UIAspectRatioConstraint")
aspect.AspectRatio = CONFIG.logoAspect
aspect.Parent = holder

local sizeLimit = Instance.new("UISizeConstraint")
sizeLimit.MaxSize = Vector2.new(1200, math.huge)
sizeLimit.Parent = holder

local pop = Instance.new("UIScale")
pop.Parent = holder

local logo = Instance.new("ImageLabel")
logo.Name = "Logo"
logo.Size = UDim2.fromScale(1, 1)
logo.BackgroundTransparency = 1
logo.ScaleType = Enum.ScaleType.Fit
logo.Image = CONFIG.stageImages[1]
logo.ZIndex = 2
logo.Parent = holder

-- second image for cross-fading between stages
local logoNext = logo:Clone()
logoNext.Name = "LogoNext"
logoNext.ImageTransparency = 1
logoNext.Parent = holder

-- loading bar
local bar = Instance.new("Frame")
bar.Name = "Bar"
bar.AnchorPoint = Vector2.new(0.5, 0.5)
bar.Position = UDim2.fromScale(0.5, 0.78)
bar.Size = UDim2.new(0.42, 0, 0, 30)
bar.BackgroundColor3 = Color3.fromRGB(29, 24, 58)
bar.Parent = root
corner(bar, UDim.new(1, 0))

local barStroke = Instance.new("UIStroke")
barStroke.Color = INK
barStroke.Thickness = 5
barStroke.Parent = bar

local barLimit = Instance.new("UISizeConstraint")
barLimit.MaxSize = Vector2.new(720, math.huge)
barLimit.MinSize = Vector2.new(220, 0)
barLimit.Parent = bar

local fill = Instance.new("Frame")
fill.Name = "Fill"
fill.Size = UDim2.fromScale(0, 1)
fill.BackgroundColor3 = Color3.new(1, 1, 1)
fill.BorderSizePixel = 0
fill.Parent = bar
corner(fill, UDim.new(1, 0))

local fillGradient = Instance.new("UIGradient")
fillGradient.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, ICE),
	ColorSequenceKeypoint.new(0.45, ICE_DEEP),
	ColorSequenceKeypoint.new(0.55, SAND),
	ColorSequenceKeypoint.new(1, SAND_DEEP),
})
fillGradient.Parent = fill

-- glossy strip on the top half of the fill, like the letters
local gloss = Instance.new("Frame")
gloss.Name = "Gloss"
gloss.AnchorPoint = Vector2.new(0.5, 0)
gloss.Position = UDim2.new(0.5, 0, 0, 4)
gloss.Size = UDim2.new(1, -14, 0.32, 0)
gloss.BackgroundColor3 = Color3.new(1, 1, 1)
gloss.BackgroundTransparency = 0.45
gloss.BorderSizePixel = 0
gloss.Parent = fill
corner(gloss, UDim.new(1, 0))

local label = Instance.new("TextLabel")
label.Name = "Percent"
label.AnchorPoint = Vector2.new(0.5, 0)
label.Position = UDim2.new(0.5, 0, 1, 14)
label.Size = UDim2.new(1, 0, 0, 34)
label.BackgroundTransparency = 1
label.Font = Enum.Font.FredokaOne
label.TextScaled = true
label.TextColor3 = Color3.new(1, 1, 1)
label.Text = CONFIG.loadingText .. " 0 %"
label.Parent = bar

local labelStroke = Instance.new("UIStroke")
labelStroke.Color = INK
labelStroke.Thickness = 3
labelStroke.Parent = label

gui.Parent = playerGui

------------------------------------------------------------------ effects
local function shake(strength: number, duration: number)
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < duration do
			local k = 1 - (os.clock() - t0) / duration
			holder.Position = UDim2.new(0.5, math.random(-strength, strength) * k,
				0.42, math.random(-strength, strength) * k)
			RunService.RenderStepped:Wait()
		end
		holder.Position = UDim2.fromScale(0.5, 0.42)
	end)
end

local function flash()
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(CONFIG.cubeCenter.X, CONFIG.cubeCenter.Y)
	f.Size = UDim2.fromScale(0.05, 0.05 * CONFIG.logoAspect)
	f.BackgroundColor3 = Color3.new(1, 1, 1)
	f.BackgroundTransparency = 0.1
	f.ZIndex = 4
	f.Parent = holder
	corner(f, UDim.new(1, 0))
	local grow = TweenService:Create(f, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = UDim2.fromScale(0.32, 0.32 * CONFIG.logoAspect),
		BackgroundTransparency = 1,
	})
	grow.Completed:Once(function()
		f:Destroy()
	end)
	grow:Play()
end

local function burstShards()
	local cx, cy = CONFIG.cubeCenter.X, CONFIG.cubeCenter.Y
	for i = 1, CONFIG.shardCount do
		local s = Instance.new("ImageLabel")
		s.BackgroundTransparency = 1
		s.Image = CONFIG.shardImages[(i - 1) % #CONFIG.shardImages + 1]
		s.AnchorPoint = Vector2.new(0.5, 0.5)
		local size = 0.035 + math.random() * 0.035
		s.Size = UDim2.fromScale(size, size * CONFIG.logoAspect)
		s.Position = UDim2.fromScale(
			cx + (math.random() - 0.5) * CONFIG.cubeSize.X * 0.6,
			cy + (math.random() - 0.5) * CONFIG.cubeSize.Y * 0.6
		)
		s.Rotation = math.random(0, 360)
		s.ZIndex = 3
		s.Parent = holder

		local angle = (i / CONFIG.shardCount) * math.pi * 2 + math.random() * 0.5
		local dist = 0.10 + math.random() * 0.14
		local dx = math.cos(angle) * dist
		local dy = math.sin(angle) * dist * CONFIG.logoAspect * 0.5
		local fly = TweenService:Create(s, TweenInfo.new(0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Position = UDim2.fromScale(s.Position.X.Scale + dx, s.Position.Y.Scale + dy),
			Rotation = s.Rotation + math.random(-200, 200),
		})
		-- then fall and fade
		local fall = TweenService:Create(s, TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Position = UDim2.fromScale(s.Position.X.Scale + dx * 1.3, s.Position.Y.Scale + dy + 0.9),
			ImageTransparency = 1,
		})
		fly.Completed:Once(function()
			fall:Play()
		end)
		fall.Completed:Once(function()
			s:Destroy()
		end)
		fly:Play()
	end
end

local function popLogo(amount: number)
	pop.Scale = 1 + amount
	TweenService:Create(pop, TweenInfo.new(0.45, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

local swapId = 0
local function swapTo(image: string, duration: number)
	swapId += 1
	local id = swapId
	logoNext.Image = image
	logoNext.ImageTransparency = 1
	local info = TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(logoNext, info, { ImageTransparency = 0 }):Play()
	local out = TweenService:Create(logo, info, { ImageTransparency = 1 })
	out.Completed:Once(function()
		if id ~= swapId then
			return
		end
		logo.Image = image
		logo.ImageTransparency = 0
		logoNext.ImageTransparency = 1
	end)
	out:Play()
end

local stage = 0
local function setStage(n: number)
	if n <= stage then
		return
	end
	stage = n
	swapTo(CONFIG.stageImages[n + 1], if n < 3 then 0.08 else 0.22)
	if n < 3 then
		shake(4 + n * 3, 0.25)
		popLogo(0.02)
	else
		shake(14, 0.4)
		flash()
		burstShards()
		popLogo(0.07)
	end
end

------------------------------------------------------------------ progress
-- our own images first, so the stage swaps never flicker
local own = {}
for _, id in ipairs(CONFIG.stageImages) do
	table.insert(own, id)
end
for _, id in ipairs(CONFIG.shardImages) do
	table.insert(own, id)
end
ContentProvider:PreloadAsync(own)

local target = 0
local finished = false

task.spawn(function()
	if not game:IsLoaded() then
		game.Loaded:Wait()
	end
	target = 0.3

	local list: { Instance } = {}
	for _, container in ipairs({ workspace, ReplicatedStorage, StarterGui }) do
		for _, d in ipairs(container:GetDescendants()) do
			table.insert(list, d)
		end
	end
	-- preload in chunks so the bar moves steadily
	local chunk = 40
	local total = math.max(#list, 1)
	for i = 1, #list, chunk do
		local part = table.move(list, i, math.min(i + chunk - 1, #list), 1, {})
		ContentProvider:PreloadAsync(part)
		target = 0.3 + 0.7 * math.min(i + chunk - 1, total) / total
	end
	target = 1
	finished = true
end)

local start = os.clock()
local shown = 0
while true do
	local dt = RunService.RenderStepped:Wait()
	local timeCap = (os.clock() - start) / CONFIG.minDuration
	local goal = math.min(target, timeCap)
	-- ease towards the goal, then snap once close enough
	if goal - shown < 0.002 then
		shown = math.max(shown, goal)
	else
		shown += (goal - shown) * math.min(1, dt * 4)
	end

	fill.Size = UDim2.fromScale(math.max(shown, 0.06), 1)
	fill.Visible = shown > 0.001
	label.Text = string.format("%s %d %%", CONFIG.loadingText, math.floor(shown * 100 + 0.5))

	for i, t in ipairs(CONFIG.thresholds) do
		if shown >= t then
			setStage(i)
		end
	end

	if finished and shown >= 0.999 then
		break
	end
end

label.Text = CONFIG.loadingText .. " 100 %"
task.wait(CONFIG.holdAtEnd)
local fade = TweenService:Create(root, TweenInfo.new(CONFIG.fadeOut), { GroupTransparency = 1 })
fade:Play()
fade.Completed:Wait()
gui:Destroy()
