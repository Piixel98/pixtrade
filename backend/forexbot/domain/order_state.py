from forexbot.domain.entities import Order
from forexbot.domain.enums import OrderStatus

ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.CREATED: {OrderStatus.SUBMITTED, OrderStatus.CANCELLED, OrderStatus.REJECTED},
    OrderStatus.SUBMITTED: {OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
    OrderStatus.ACCEPTED: {
        OrderStatus.PARTIALLY_FILLED,
        OrderStatus.FILLED,
        OrderStatus.CANCELLED,
        OrderStatus.EXPIRED,
        OrderStatus.REJECTED,
    },
    OrderStatus.PARTIALLY_FILLED: {OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED},
    OrderStatus.FILLED: set(),
    OrderStatus.CANCELLED: set(),
    OrderStatus.REJECTED: set(),
    OrderStatus.EXPIRED: set(),
}


class InvalidOrderTransition(ValueError):
    """Raised when an order status transition is not allowed by the state machine."""


def transition_order(order: Order, new_status: OrderStatus, reason: str | None = None) -> Order:
    if new_status not in ALLOWED_TRANSITIONS[order.status]:
        raise InvalidOrderTransition(f"Cannot transition order from {order.status} to {new_status}")
    order.status = new_status
    if new_status == OrderStatus.REJECTED:
        order.reject_reason = reason
    return order
