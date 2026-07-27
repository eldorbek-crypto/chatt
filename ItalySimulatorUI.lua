-- ItalySimulatorUI.lua
-- Place this in a ScreenGui inside StarterGui

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local player = Players.LocalPlayer
local leaderstats = player:WaitForChild("leaderstats")

local screenGui = script.Parent
local hud = screenGui:WaitForChild("HUD") -- Assuming you have a frame named HUD

local strengthLabel = hud:WaitForChild("StrengthLabel")
local coinsLabel = hud:WaitForChild("CoinsLabel")
local timerLabel = hud:WaitForChild("TimerLabel")

-- Update Stats
leaderstats.Strength.Changed:Connect(function(val)
	strengthLabel.Text = "ITALIA POWER: " .. math.floor(val)
end)

leaderstats.Coins.Changed:Connect(function(val)
	coinsLabel.Text = "LIRA: " .. val
end)

-- Boss Countdown Logic
local timeLeft = 300
spawn(function()
	while true do
		wait(1)
		timeLeft = timeLeft - 1
		if timeLeft < 0 then timeLeft = 300 end
		
		local mins = math.floor(timeLeft / 60)
		local secs = timeLeft % 60
		timerLabel.Text = string.format("MEGA BRAINROT: %02d:%02d", mins, secs)
	end
end)

-- Listen for Boss Message
ReplicatedStorage:WaitForChild("BossMessage").OnClientEvent:Connect(function(msg)
	print("SERVER MESSAGE: " .. msg)
	-- You could show a big pop-up on screen here
end)
