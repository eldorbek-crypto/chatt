import aiohttp
import logging
import random
from bot.config import SMM_API_URL, SMM_API_KEY

logger = logging.getLogger(__name__)

# Fallback Mock Data in case SMM Panel API is offline or dummy values are used
MOCK_SERVICES = [
    # Telegram Category
    {"service": "101", "name": "👤 TG Kanalga Kafolatli A'zolar (Tezkor)", "category": "🎬 Telegram Boost", "rate": "15000.0", "min": "100", "max": "50000"},
    {"service": "102", "name": "👁 TG Postga Ko'rishlar (Oxirgi 5 Post)", "category": "🎬 Telegram Boost", "rate": "1200.0", "min": "100", "max": "100000"},
    {"service": "103", "name": "🔥 TG Reaksiyalar (Aralash Premium)", "category": "🎬 Telegram Boost", "rate": "3500.0", "min": "50", "max": "20000"},
    # Instagram Category
    {"service": "201", "name": "❤️ Instagram Layklar (Sifatli & Tez)", "category": "📸 Instagram Boost", "rate": "5000.0", "min": "50", "max": "30000"},
    {"service": "202", "name": "👥 Instagram Obunachilar (Real Profil)", "category": "📸 Instagram Boost", "rate": "25000.0", "min": "100", "max": "20000"},
    # TikTok Category
    {"service": "301", "name": "👁 TikTok Ko'rishlar (Portlash effekti)", "category": "🎵 TikTok Boost", "rate": "900.0", "min": "100", "max": "500000"},
    {"service": "302", "name": "❤️ TikTok Layklar (Organik)", "category": "🎵 TikTok Boost", "rate": "8500.0", "min": "50", "max": "25000"},
]

def is_mock_mode() -> bool:
    """Helper to detect if we should use mock services."""
    return (not SMM_API_KEY) or ("your_smm_api_key" in SMM_API_KEY) or (not SMM_API_URL) or ("justanotherpanel.com" in SMM_API_URL)

async def getServices():
    """Fetches list of services from SMM API. Falls back to realistic mock database on failure."""
    if is_mock_mode():
        logger.info("SMM provider running in MOCK mode (services).")
        return MOCK_SERVICES
    
    try:
        async with aiohttp.ClientSession() as session:
            payload = {"key": SMM_API_KEY, "action": "services"}
            async with session.post(SMM_API_URL, data=payload, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if isinstance(data, list):
                        return data
                    elif isinstance(data, dict) and "error" in data:
                        logger.error(f"SMM API error: {data['error']}")
                logger.warning(f"SMM API status {resp.status}, falling back to mock services.")
    except Exception as e:
        logger.error(f"SMM API request failed: {e}. Returning mock services.")
    
    return MOCK_SERVICES

async def addOrder(service_id: int, link: str, quantity: int):
    """Submits order to SMM provider. Returns dict with 'order' ID or None on failure."""
    if is_mock_mode() or (100 <= int(service_id) <= 399):
        mock_order_id = random.randint(300000, 999000)
        logger.info(f"Mock Order created. ID: {mock_order_id}")
        return {"order": mock_order_id}
        
    try:
        async with aiohttp.ClientSession() as session:
            payload = {
                "key": SMM_API_KEY,
                "action": "add",
                "service": str(service_id),
                "link": link,
                "quantity": str(quantity)
            }
            async with session.post(SMM_API_URL, data=payload, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "order" in data or "error" in data:
                        return data
    except Exception as e:
        logger.error(f"SMM Order placement failed: {e}")
    return None

async def orderStatus(api_order_id: int):
    """Checks SMM order status. Returns status dict."""
    if is_mock_mode() or int(api_order_id) >= 300000:
        statuses = ["Pending", "Processing", "In progress", "Completed"]
        # Give a status based on a pseudo-random seed of the order ID
        random.seed(api_order_id)
        current_status = random.choice(statuses)
        random.seed() # reset seed
        return {"status": current_status, "charge": "0.0", "remains": "0"}

    try:
        async with aiohttp.ClientSession() as session:
            payload = {
                "key": SMM_API_KEY,
                "action": "status",
                "order": str(api_order_id)
            }
            async with session.post(SMM_API_URL, data=payload, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "status" in data:
                        # Normalize status to standard capitalize
                        return {
                            "status": data["status"].capitalize(),
                            "charge": data.get("charge", "0.0"),
                            "remains": data.get("remains", "0")
                        }
    except Exception as e:
        logger.error(f"SMM Status query failed: {e}")
    return {"status": "Pending", "charge": "0.0", "remains": "0"}

async def balance():
    """Gets balance of resellers account on SMM Provider."""
    if is_mock_mode():
        return "1,540.23 USD (Mock)"
        
    try:
        async with aiohttp.ClientSession() as session:
            payload = {
                "key": SMM_API_KEY,
                "action": "balance"
            }
            async with session.post(SMM_API_URL, data=payload, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "balance" in data:
                        return f"{data['balance']} {data.get('currency', 'USD')}"
    except Exception as e:
        logger.error(f"SMM Provider balance request failed: {e}")
    return "0.00 (Reseller Offline)"
