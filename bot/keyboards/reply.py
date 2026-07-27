from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Renders main application keyboards with rich premium emojis."""
    buttons = [
        [
            KeyboardButton(text="🛍 Xizmatlar"), 
            KeyboardButton(text="👤 Profil")
        ],
        [
            KeyboardButton(text="💸 Balans to'ldirish"), 
            KeyboardButton(text="📦 Buyurtmalarim")
        ],
        [
            KeyboardButton(text="🎁 Promo-kod"), 
            KeyboardButton(text="🤝 Referal")
        ],
        [
            KeyboardButton(text="📞 Support")
        ]
    ]
    if is_admin:
        # Extra spacing for clarity
        buttons.append([KeyboardButton(text="👑 Admin Panel")])
        
    return ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True,
        keep_placeholder=True,
        input_field_placeholder="Quyidagi menyudan birini tanlang 👇"
    )

def get_back_button() -> ReplyKeyboardMarkup:
    """Standard back shortcut key."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⬅️ Bosh menyuga qaytish")]],
        resize_keyboard=True
    )
