from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.config import COIN_SYMBOL
import math

def make_category_keyboard(categories: list, page: int = 0, page_size: int = 6) -> InlineKeyboardMarkup:
    """Renders a paginated grid of unique service categories."""
    total_pages = math.ceil(len(categories) / page_size)
    if total_pages == 0:
        return InlineKeyboardMarkup(inline_keyboard=[])
        
    # Safe guards
    if page < 0:
        page = 0
    if page >= total_pages:
        page = total_pages - 1
        
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_categories = categories[start_idx:end_idx]
    
    keyboard = []
    # Add category buttons
    for name, original_idx in page_categories:
        # Avoid long names breaking visual layout
        display_name = name if len(name) < 28 else name[:25] + "..."
        keyboard.append([InlineKeyboardButton(text=f"📁 {display_name}", callback_data=f"cat_sel:{original_idx}")])
        
    # Nav buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀ Orqaga", callback_data=f"cat_page:{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶", callback_data=f"cat_page:{page + 1}"))
        
    if nav_row:
        keyboard.append(nav_row)
        
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_service_keyboard(services_in_cat: list, cat_idx: int, page: int = 0, page_size: int = 5) -> InlineKeyboardMarkup:
    """Renders services within a category with markup calculations shown."""
    total_pages = math.ceil(len(services_in_cat) / page_size)
    if total_pages == 0:
        keyboard = [[InlineKeyboardButton(text="❌ Bu bo'limda xizmatlar topilmadi", callback_data="none")]]
        keyboard.append([InlineKeyboardButton(text="↩️ Bo'limlarga qaytish", callback_data="cat_page:0")])
        return InlineKeyboardMarkup(inline_keyboard=keyboard)
        
    if page < 0:
        page = 0
    if page >= total_pages:
        page = total_pages - 1
        
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_services = services_in_cat[start_idx:end_idx]
    
    keyboard = []
    for svc in page_services:
        charge_text = f"{svc['display_rate']:.2f} {COIN_SYMBOL} per 1k"
        svc_name = svc['name']
        display_name = svc_name if len(svc_name) < 22 else svc_name[:19] + "..."
        keyboard.append([
            InlineKeyboardButton(
                text=f"⚡ {display_name} | {charge_text}",
                callback_data=f"svc_sel:{svc['service']}"
            )
        ])
        
    # NavigationRow
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀ Orqaga", callback_data=f"svc_page:{cat_idx}:{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶", callback_data=f"svc_page:{cat_idx}:{page + 1}"))
        
    if nav_row:
        keyboard.append(nav_row)
        
    keyboard.append([InlineKeyboardButton(text="↩️ Boshqa bo'limlar", callback_data="cat_page:0")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_confirmation_keyboard(service_id: int) -> InlineKeyboardMarkup:
    """Returns order submit/cancel confirmation buttons."""
    keyboard = [
        [
            InlineKeyboardButton(text="✅ Ha, Tasdiqlayman", callback_data=f"order_confirm:{service_id}"),
            InlineKeyboardButton(text="❌ Yo'q, Bekor qilish", callback_data="order_cancel")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_orders_keyboard(orders: list, page: int = 0, has_next: bool = False) -> InlineKeyboardMarkup:
    """Paginated user orders database overview."""
    keyboard = []
    
    for ord in orders:
        btn_text = f"📦 #{ord['id']} | ID:{ord['api_order_id'] or 'MOCK'} | {ord['status']}"
        keyboard.append([InlineKeyboardButton(text=btn_text, callback_data=f"ord_details:{ord['id']}")])
        
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀ Orqaga", callback_data=f"orders_page:{page - 1}"))
    if has_next:
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶", callback_data=f"orders_page:{page + 1}"))
        
    if nav_row:
        keyboard.append(nav_row)
        
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_admin_menu() -> InlineKeyboardMarkup:
    """Inline manager keyboard panel."""
    keyboard = [
        [
            InlineKeyboardButton(text="📊 Statistika", callback_data="adm_stats"),
            InlineKeyboardButton(text="💸 SMM API Balans", callback_data="adm_smm_bal")
        ],
        [
            InlineKeyboardButton(text="➕ Balans Qo'shish", callback_data="adm_add_bal"),
            InlineKeyboardButton(text="➖ Balans Ayirish", callback_data="adm_sub_bal")
        ],
        [
            InlineKeyboardButton(text="📢 Broadcast Xabar", callback_data="adm_broadcast"),
            InlineKeyboardButton(text="🎫 Promo Yozish", callback_data="adm_add_promo")
        ],
        [
            InlineKeyboardButton(text="⚙️ Ustama (%)", callback_data="adm_set_margin"),
            InlineKeyboardButton(text="🤝 Referal Bonusi", callback_data="adm_set_ref")
        ],
        [
            InlineKeyboardButton(text="🎟 Promo-kodlar ro'yxati", callback_data="adm_promo_list")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_ref_withdraw_or_topup() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text="💳 Balansni to'ldirish", callback_data="user_topup_btn"),
            InlineKeyboardButton(text="🤝 Do'stlarni taklif qilish", callback_data="invite_friends")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def make_promo_list_keyboard(promos: list) -> InlineKeyboardMarkup:
    keyboard = []
    for promo in promos:
        keyboard.append([
            InlineKeyboardButton(
                text=f"❌ O'chirish: {promo['code']} ({promo['reward_amount']} UZS)",
                callback_data=f"del_promo:{promo['code']}"
            )
        ])
    keyboard.append([InlineKeyboardButton(text="↩️ Orqaga", callback_data="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)
