from app.models.customer_email import CustomerEmail
from app.schemas.customer_email import CustomerEmailCreate, CustomerEmailUpdate
from app.repositories.base import BaseRepository

class CustomerEmailRepository(BaseRepository[CustomerEmail, CustomerEmailCreate, CustomerEmailUpdate]):
    pass

customer_email_repository = CustomerEmailRepository(CustomerEmail)
