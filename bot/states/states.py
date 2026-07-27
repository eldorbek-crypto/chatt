from aiogram.fsm.state import State, StatesGroup

class UserStates(StatesGroup):
    waiting_for_promo = State()
    waiting_for_topup_amount = State()
    waiting_for_support_msg = State()

class OrderStates(StatesGroup):
    waiting_for_link = State()
    waiting_for_quantity = State()
    waiting_for_confirmation = State()

class AdminStates(StatesGroup):
    waiting_for_add_balance_user = State()
    waiting_for_add_balance_amount = State()
    waiting_for_sub_balance_user = State()
    waiting_for_sub_balance_amount = State()
    waiting_for_broadcast_msg = State()
    waiting_for_promo_code_details = State()
    waiting_for_markup_percent = State()
