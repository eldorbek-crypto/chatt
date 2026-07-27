-- PastaDumbbell Server Script
-- Place this inside a Tool named "PastaDumbbell"

local tool = script.Parent
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local function onActivated()
	local char = tool.Parent
	local player = game.Players:GetPlayerFromCharacter(char)
	
	if player then
		local strength = player.leaderstats.Strength
		local multi = player:GetAttribute("StrengthMultiplier") or 1
		local permMulti = player:GetAttribute("PermanentMultiplier") or 1
		
		strength.Value = strength.Value + (1 * multi * permMulti)
		
		print("+ " .. (1 * multi * permMulti) .. " Italia Power!")
	end
end

tool.Activated:Connect(onActivated)
