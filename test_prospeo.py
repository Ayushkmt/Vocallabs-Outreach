from config import get_settings
from utils.http import build_session

from services.prospeo import ProspeoService

settings = get_settings()

session = build_session()

prospeo = ProspeoService(
    api_key=settings.prospeo_api_key,
    session=session,
)

result = prospeo.find_contacts("stripe.com")

print(result)