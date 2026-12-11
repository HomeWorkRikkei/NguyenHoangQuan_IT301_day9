from collections import deque

VIP_STREAK = 3


class PriorityDesk:
    def __init__(self) -> None:
        self.vip: deque[str] = deque()
        self.normal: deque[str] = deque()
        self._seen: set[str] = set()
        self._vip_streak: int = 0

    def add(self, code: str, is_vip: bool = False) -> bool:
        if code in self._seen:  # O(1) kiểm tra trùng trong cả hai hàng
            return False
        self._seen.add(code)
        if is_vip:
            self.vip.append(code)  # O(1) thêm vào cuối hàng VIP
        else:
            self.normal.append(code)  # O(1) thêm vào cuối hàng thường
        return True

    def serve(self) -> str | None:
        if not self.vip and not self.normal:
            return None

        # Đã đủ chuỗi VIP liên tiếp và có khách thường chờ -> ưu tiên 1 khách thường rồi reset chuỗi
        if self._vip_streak >= VIP_STREAK and self.normal:
            code = self.normal.popleft()  # O(1) lấy khách thường vào trước
            self._seen.discard(code)
            self._vip_streak = 0
            return code

        if self.vip:
            code = self.vip.popleft()  # O(1) lấy khách VIP vào trước
            self._seen.discard(code)
            self._vip_streak += 1
            return code

        # Chỉ còn khách thường
        code = self.normal.popleft()  # O(1)
        self._seen.discard(code)
        self._vip_streak = 0
        return code

    def waiting(self) -> tuple[int, int]:
        return (len(self.vip), len(self.normal))


def serve_all(desk: PriorityDesk) -> list[str]:
    result: list[str] = []
    while True:
        nxt = desk.serve()
        if nxt is None:
            break
        result.append(nxt)
    return result