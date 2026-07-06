from app.models.customer_email import CustomerEmail
from app.schemas.customer_email import CustomerEmailCreate, CustomerEmailUpdate
from app.repositories.customer_email import customer_email_repository
from app.services.base import BaseService

class CustomerEmailService(BaseService[CustomerEmail, CustomerEmailCreate, CustomerEmailUpdate]):
    # Add business logic/methods unique to CustomerEmail (e.g. trigger auto-replies) here
    pass

customer_email_service = CustomerEmailService(customer_email_repository)
