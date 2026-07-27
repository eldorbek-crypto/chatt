-- WallService.lua
-- Place this in ServerScriptService

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

-- RemoteEvent for damaging walls
local PunchWallEvent = Instance.new("RemoteEvent")
PunchWallEvent.Name = "PunchWall"
PunchWallEvent.Parent = ReplicatedStorage

local function onPunchAttempt(player, wallInstance)
	if not wallInstance or not wallInstance:IsA("BasePart") then return end
	if not wallInstance:GetAttribute("IsWall") then return end
	
	local char = player.Character
	if not char or (char.PrimaryPart.Position - wallInstance.Position).Magnitude > 15 then
		return -- Too far
	end

	local strength = player.leaderstats.Strength.Value
	local currentHP = wallInstance:GetAttribute("Health") or 100
	local damage = math.max(1, strength) -- Damage based on strength

	local newHP = currentHP - damage
	wallInstance:SetAttribute("Health", newHP)

	-- Feed back to client (Pop-up logic can be handled here or on client)
	
	if newHP <= 0 then
		-- Wall Broken!
		wallInstance.CanCollide = false
		wallInstance.Transparency = 0.8
		
		-- Logic for Zone entry
		print(player.Name .. " broke through to a new zone!")
		
		-- Wall will reset when they return (handled by a separate trigger or timer)
	end
end

PunchWallEvent.OnServerEvent:Connect(onPunchAttempt)

-- Helper to setup walls in the map
local function setupMapWalls()
	for _, obj in ipairs(workspace:GetDescendants()) do
		if obj:IsA("BasePart") and obj.Name:find("ZoneWall") then
			obj:SetAttribute("IsWall", true)
			local zoneLevel = tonumber(obj.Name:match("%d+")) or 1
			obj:SetAttribute("Health", zoneLevel * 500) -- Example scaling
			obj:SetAttribute("MaxHealth", zoneLevel * 500)
		end
	end
end

setupMapWalls()
