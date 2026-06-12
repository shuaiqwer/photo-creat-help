from sqlalchemy.orm import Session

from app.models.credit_txn import CreditTransaction
from app.models.user import User


def refund_points(db: Session, user: User, points: int, reason: str) -> None:
    user.points += points
    db.add(user)
    db.add(CreditTransaction(user_id=user.id, delta=points, reason=reason))
