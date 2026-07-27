-- ProductHandler.lua
-- Place this in ServerScriptService

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")

-- PRODUCT IDs (You need to update these with your own IDs from Roblox Studio)
local PRODUCTS = {
	[12345678] = "2xStrength_Temp", -- Example ID for a temporary 2x boost
	[87654321] = "100_Strength_Instant"
}

-- GAMEPASS IDs
local GAMEPASSES = {
	[999999] = "2xStrength_Permanent"
}

-- Handle Developer Products
MarketplaceService.ProcessReceipt = function(receiptInfo)
	local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
	if not player then return Enum.ProductPurchaseDecision.NotProcessedYet end

	local productId = receiptInfo.ProductId
	
	if PRODUCTS[productId] == "2xStrength_Temp" then
		-- Apply 2x strength for 10 minutes
		player:SetAttribute("StrengthMultiplier", 2)
		spawn(function()
			wait(600)
			player:SetAttribute("StrengthMultiplier", 1)
		end)
	elseif PRODUCTS[productId] == "100_Strength_Instant" then
		player.leaderstats.Strength.Value = player.leaderstats.Strength.Value + 100
	end

	return Enum.ProductPurchaseDecision.PurchaseGranted
end

-- Function to check for GamePasses on join
local function checkGamePasses(player)
	for passId, passName in pairs(GAMEPASSES) do
		local success, hasPass = pcall(function()
			return MarketplaceService:UserOwnsGamePassAsync(player.UserId, passId)
		end)
		
		if success and hasPass then
			if passName == "2xStrength_Permanent" then
				player:SetAttribute("PermanentMultiplier", 2)
			end
		end
	end
end

Players.PlayerAdded:Connect(checkGamePasses)
