-- BossSpawner.lua
-- Place this in ServerScriptService

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local BOSS_INTERVAL = 300 -- 5 minutes

-- Create BossMessage Event if it doesn't exist
local bossMessage = ReplicatedStorage:FindFirstChild("BossMessage")
if not bossMessage then
	bossMessage = Instance.new("RemoteEvent")
	bossMessage.Name = "BossMessage"
	bossMessage.Parent = ReplicatedStorage
end

local function spawnMegaBrainrot()
	print("SPAWNING MEGA ITALIAN BRAINROT!")
	
	-- Broadcast to all players
	bossMessage:FireAllClients("MAMMA MIA! A Mega Italian Brainrot has spawned in Zone 1!")
	
	-- Logic to instance a boss/item at a spawn point
	-- For example: 
	-- local boss = ReplicatedStorage.Assets.MegaMario:Clone()
	-- boss.Parent = workspace
end

while true do
	wait(BOSS_INTERVAL)
	spawnMegaBrainrot()
end
