from aiogram.fsm.state import StatesGroup, State

class NewAd(StatesGroup):
    select_type = State()
    
    # Common / Job specific
    job_title = State()      # Or Service Name
    company_name = State()   # Or Specialist Name
    location = State()
    work_time = State()      # Or Work Format
    salary = State()         # Or Price
    tasks = State()          # Or Service Description
    requirements = State()   # Or Target Audience
    benefits = State()       # Or Brief info/Portfolio
    phone = State()
    username = State()
    
    confirm = State()
    select_tariff = State()
    upload_receipt = State()

class EditAd(StatesGroup):
    choose_field = State()   # Qaysi maydonni tahrirlash
    edit_value = State()     # Yangi qiymatni kiritish
