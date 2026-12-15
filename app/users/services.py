from telegram import User as BaleUser

from app.users.models import User
from app.users.repositories import UserRepository


class UserService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def find_or_create(self, bale_user: BaleUser) -> User:
        return self.user_repository.find_or_create(
            bale_user_id=bale_user.id,
            first_name=bale_user.first_name or None,
            last_name=bale_user.last_name or None,
            username=bale_user.username,
            language_code=bale_user.language_code,
        )

    def list(self, *, offset: int, limit: int) -> list[User]:
        return self.user_repository.list(offset=offset, limit=limit)

    def get(self, user_id: int) -> User | None:
        return self.user_repository.get(user_id)

    def create(self, data: dict) -> User:
        return self.user_repository.create(data)

    def update(self, user: User, data: dict) -> User:
        return self.user_repository.update(user, data)

    def delete(self, user: User) -> None:
        self.user_repository.delete(user)

