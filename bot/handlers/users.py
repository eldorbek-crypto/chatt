import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.database.db import (
    get_user,
    get_setting,
    get_referrals_count,
    get_referral_earnings,
    get_promo_code,
    check_used_promo,
    use_promo_code,
    create_transaction
)
from bot.keyboards.reply import get_main_menu, get_back_button
from bot.keyboards.inline import make_ref_withdraw_or_topup
from bot.states.states import UserStates
from bot.filters.admin_filter import IsAdmin
from bot.config import ADMIN_USERNAME, COIN_SYMBOL

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("start"))
async def start_handler(message: Message, state: FSMContext):
    """Greets the user and opens the main menu."""
    await state.clear()
    user_id = message.from_user.id
    
    # Check admin privileges
    is_admin = await IsAdmin()(message)
    
    keyboard = get_main_menu(is_admin=is_admin)
    
    welcome_text = (
        f"👋 <b>Assalomu alaykum, {message.from_user.full_name}!</b>\n\n"
        f"🤖 SMM Panel xizmatlarining rasmiy botiga xush kelibsiz.\n"
        f"Bu yerda siz ijtimoiy tarmoqlar (Telegram, Instagram, Tik-Tok va boshqalar) "
        f"uchun obunachilar, layklar va ko'rishlarni arzon narxda buyurtma qilishingiz mumkin!\n\n"
        f"💸 Balansingizni to'ldirish va buyurtma berishni boshlash uchun quyidagi menyudan foydalaning."
    )
    
    await message.answer(welcome_text, parse_mode="HTML", reply_markup=keyboard)

@router.message(F.text == "👤 Profil")
async def profile_handler(message: Message):
    """Renders user profile dashboard."""
    user_id = message.from_user.id
    db_user = get_user(user_id)
    if not db_user:
        await message.answer("Tizimda xatolik yuz berdi. Iltimos botni qayta ishga tushiring: /start")
        return
        
    ref_count = get_referrals_count(user_id)
    ref_earnings = get_referral_earnings(user_id)
    bot_info = await message.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"
    
    profile_text = (
        f"<b>👤 Foydalanuvchi profili</b>\n\n"
        f"🆔 ID: <code>{db_user['telegram_id']}</code>\n"
        f"⚙️ Status: {'👑 Administrator' if db_user['username'] == ADMIN_USERNAME else '👤 Mijoz'}\n"
        f"📛 Ism: <b>{db_user['full_name']}</b>\n"
        f"🌐 Username: @{db_user['username'] or 'Yo\'q'}\n\n"
        f"💰 <b>Balans:</b> <code>{db_user['balance']:.2f} {COIN_SYMBOL}</code>\n"
        f"👥 Takliflar: <code>{ref_count} ta do'st</code>\n"
        f"🎁 Hamkorlik daromadi: <code>{ref_earnings:.2f} {COIN_SYMBOL}</code>\n\n"
        f"🔗 <b>Referal havola:</b>\n<code>{ref_link}</code>"
    )
    
    await message.answer(profile_text, parse_mode="HTML", reply_markup=make_ref_withdraw_or_topup())

@router.message(F.text == "💸 Balans to'ldirish")
@router.callback_query(F.data == "user_topup_btn")
async def topup_init(event: Message | CallbackQuery, state: FSMContext):
    """Prompts reader to insert desired transaction rate."""
    message = event if isinstance(event, Message) else event.message
    await state.set_state(UserStates.waiting_for_topup_amount)
    
    cancel_kb = get_back_button()
    prompt = (
        f"💰 <b>Balans to'ldirish</b>\n\n"
        f"Iltimos, hisobingizga qo'shmoqchi bo'lgan summani kiriting (kiriting faqat raqamlarda):\n"
        f"Masalan: <code>10000</code>"
    )
    if isinstance(event, CallbackQuery):
        await event.answer()
        await message.answer(prompt, parse_mode="HTML", reply_markup=cancel_kb)
    else:
        await message.answer(prompt, parse_mode="HTML", reply_markup=cancel_kb)

@router.message(UserStates.waiting_for_topup_amount)
async def topup_amount_received(message: Message, state: FSMContext):
    """Sends manual billing instructions to user."""
    amount_str = message.text
    if not amount_str.isdigit() or int(amount_str) <= 0:
        await message.answer("❌ Noto'g'ri miqdor. Iltimos faqat musbat son kiriting.")
        return
        
    amount = int(amount_str)
    await state.clear()
    
    admin_kb = get_main_menu(is_admin=await IsAdmin()(message))
    billing_instructions = (
        f"💸 <b>Balans To'ldirish So'rovi:</b> <code>{amount:,} {COIN_SYMBOL}</code>\n\n"
        f"Balansni to'ldirish uchun quyidagi hisobga to'lovni amalga oshiring:\n\n"
        f"💳 <b>Karta (HUMO / Uzcard):</b>\n<code>8600 1243 5678 9012</code>\n"
        f"👤 Qabul qiluvchi: <b>Eldorbek R. (SMM Reseller)</b>\n\n"
        f"⚠️ <b>Muhim eslatma:</b>\n"
        f"To'lovni amalga oshirganingizdan so'ng, to'lov cheki yoki skrinshotini "
        f"<b>📞 Support</b> bo'limi orqali adminga yuboring.\n"
        f"Operator to'lovni tasdiqlashi bilan balans profilingizda aks etadi."
    )
    await message.answer(billing_instructions, parse_mode="HTML", reply_markup=admin_kb)

@router.message(F.text == "🎁 Promo-kod")
async def promo_init(message: Message, state: FSMContext):
    """Enters states to register code."""
    await state.set_state(UserStates.waiting_for_promo)
    await message.answer(
        "🎁 <b>Promo-kodni kiriting:</b>\n\nPromo-kodni botga yozib yuboring.",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )

@router.message(UserStates.waiting_for_promo)
async def promo_process(message: Message, state: FSMContext):
    """Validates and processes active promo code requests."""
    code_input = message.text.strip().upper()
    user_id = message.from_user.id
    
    is_admin = await IsAdmin()(message)
    main_menu_kb = get_main_menu(is_admin=is_admin)
    
    promo = get_promo_code(code_input)
    if not promo:
        await message.answer("❌ Bunday promo-kod mavjud emas yoki muddati tugagan.", reply_markup=main_menu_kb)
        await state.clear()
        return
        
    # Check user usage
    if check_used_promo(user_id, promo["id"]):
        await message.answer("❌ Siz ushbu promo-koddan allaqachon foydalangansiz.", reply_markup=main_menu_kb)
        await state.clear()
        return
        
    # Check general limits
    if promo["usages_count"] >= promo["usages_limit"]:
        await message.answer("❌ Afsuski, bu promo-koddan foydalanish soni maksimal chegaraga yetgan.", reply_markup=main_menu_kb)
        await state.clear()
        return
        
    # Register promo use successfully
    success = use_promo_code(
        user_id=user_id,
        promo_id=promo["id"],
        code=promo["code"],
        reward=promo["reward_amount"]
    )
    
    if success:
        await message.answer(
            f"🎉 <b>Promo-kod muvaffaqiyatli faollashtirildi!</b>\n\n"
            f"💰 Balansingizga +<code>{promo['reward_amount']:.2f} {COIN_SYMBOL}</code> qo'shildi.",
            parse_mode="HTML",
            reply_markup=main_menu_kb
        )
    else:
        await message.answer("❌ Tizim xatoligi sababli promo-kodni faollashtirib bo'lmadi.", reply_markup=main_menu_kb)
        
    await state.clear()

@router.message(F.text == "🤝 Referal")
@router.callback_query(F.data == "invite_friends")
async def referral_handler(event: Message | CallbackQuery):
    """Explains refer-and-earn benefits and provides link."""
    message = event if isinstance(event, Message) else event.message
    user_id = event.from_user.id
    
    ref_count = get_referrals_count(user_id)
    ref_earnings = get_referral_earnings(user_id)
    bot_info = await message.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"
    
    bonus_val = get_setting("referral_bonus", "500")
    
    info_text = (
        f"<b>🤝 Do'stlarni taklif qiling va pul ishlang!</b>\n\n"
        f"Do'stlaringizga o'z referal havolangizni ulashing. Ular birinchi marta botni "
        f"ishga tushirganlarida, profilingizga bonus taqdim etiladi!\n\n"
        f"💸 <b>Har bir taklif uchun bonus:</b> <code>{bonus_val} {COIN_SYMBOL}</code>\n"
        f"👥 Jami takliflaringiz count: <code>{ref_count} ta taklif</code>\n"
        f"💰 Ishlangan daromad: <code>{ref_earnings:.2f} {COIN_SYMBOL}</code>\n\n"
        f"🔗 <b>Referal havola:</b>\n"
        f"<code>{ref_link}</code>"
    )
    if isinstance(event, CallbackQuery):
        await event.answer()
        await message.answer(info_text, parse_mode="HTML")
    else:
        await message.answer(info_text, parse_mode="HTML")

@router.message(F.text == "📞 Support")
async def support_handler(message: Message, state: FSMContext):
    """Routes client question directly into support inbox of administrator."""
    await state.set_state(UserStates.waiting_for_support_msg)
    await message.answer(
        f"📞 <b>Support (Qo'llab-quvvatlash)</b>\n\n"
        f"Savollaringiz bormi? Yoki hisob to'ldirish chekini yubormoqchimisiz?\n\n"
        f"Matnli murojaatingiz yoki to'lov chekini (rasm/screenshot) ushbu botga yuboring. "
        f"Adminlarimiz tez fursatda javob berishadi.\n"
        f"Tik-tok/TG savollaringizni to'liq bayon eting.\n\n"
        f"⚠️ Yoki to'g'ridan-to'g'ri murojaat: @{ADMIN_USERNAME}",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )

@router.message(UserStates.waiting_for_support_msg)
async def support_msg_forward(message: Message, state: FSMContext):
    """Forwards support tickets to admin."""
    # Find cached Admin TG ID
    admin_id_str = get_setting("admin_telegram_id", "")
    is_admin = await IsAdmin()(message)
    main_menu_kb = get_main_menu(is_admin=is_admin)
    
    if not admin_id_str:
        # Get from config
        await message.answer(
            f"❌ Xabar yuborilmadi. Administrator botni hali ishga tushirmagan. "
            f"Murojaatingizni to'g'ridan-to'g'ri @{ADMIN_USERNAME} ga yuboring.",
            reply_markup=main_menu_kb
        )
        await state.clear()
        return

    admin_id = int(admin_id_str)
    
    # Send user details header to admin
    user_header = (
        f"📥 <b>Yangi Murojaat!</b>\n"
        f"👤 Kimdan: {message.from_user.full_name}\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"🌐 Username: @{message.from_user.username or 'Yo`q'}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"Murojaat mazmuni 👇"
    )
    
    try:
        # First send header
        await message.bot.send_message(chat_id=admin_id, text=user_header, parse_mode="HTML")
        # Then forward message
        await message.forward(chat_id=admin_id)
        
        await message.answer(
            f"✅ <b>Murojaatingiz adminga yetkazildi!</b>\n"
            f"Adminlarimiz tezda ko'rib chiqib, sizga javob yozishadi.",
            parse_mode="HTML",
            reply_markup=main_menu_kb
        )
    except Exception as e:
        logger.error(f"Support forward failed: {e}")
        await message.answer(
            f"❌ Xabarni yuborishda muammo yuz berdi. "
            f"Qayta urinish uchun @{ADMIN_USERNAME} ga yozing.",
            reply_markup=main_menu_kb
        )
        
    await state.clear()

@router.message(F.text == "⬅️ Bosh menyuga qaytish")
async def back_button_handler(message: Message, state: FSMContext):
    """Fallback handler to drop state and return home."""
    await state.clear()
    is_admin = await IsAdmin()(message)
    await message.answer("Bosh menyudasiz.", reply_markup=get_main_menu(is_admin=is_admin))
