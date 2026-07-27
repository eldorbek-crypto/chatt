-- MasterHandler.lua
-- Place this in ServerScriptService

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local PlayerDataStore = DataStoreService:GetDataStore("ItalianBrainrotStats_v1")

local function setupPlayerData(player)
	local leaderstats = Instance.new("Folder")
	leaderstats.Name = "leaderstats"
	leaderstats.Parent = player

	local strength = Instance.new("NumberValue")
	strength.Name = "Strength"
	strength.Value = 0
	strength.Parent = leaderstats

	local coins = Instance.new("NumberValue")
	coins.Name = "Coins"
	coins.Value = 0
	coins.Parent = leaderstats

	local zonesUnlocked = Instance.new("IntValue")
	zonesUnlocked.Name = "ZonesUnlocked"
	zonesUnlocked.Value = 1
	zonesUnlocked.Parent = player -- Hidden stat for progression

	-- Load Data
	local success, data = pcall(function()
		return PlayerDataStore:GetAsync(tostring(player.UserId))
	end)

	if success and data then
		strength.Value = data.Strength or 0
		coins.Value = data.Coins or 0
		zonesUnlocked.Value = data.Zones or 1
	end
end

local function savePlayerData(player)
	local success, err = pcall(function()
		PlayerDataStore:SetAsync(tostring(player.UserId), {
			Strength = player.leaderstats.Strength.Value,
			Coins = player.leaderstats.Coins.Value,
			Zones = player.ZonesUnlocked.Value
		})
	end)
	if not success then
		warn("Could not save data for " .. player.Name .. ": " .. err)
	end
end

Players.PlayerAdded:Connect(setupPlayerData)
Players.PlayerRemoving:Connect(savePlayerData)

-- Periodic Autosave
spawn(function()
	while wait(300) do
		for _, player in ipairs(Players:GetPlayers()) do
			savePlayerData(player)
		end
	end
end)
