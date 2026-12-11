# PHÂN TÍCH BÀI 11: HÀNG CHỜ CHĂM SÓC KHÁCH HÀNG TIKI ƯU TIÊN KHÁCH TIKINOW

---

## 1. Input / Output & Bẫy dữ liệu

### Đặc tả giao diện (`add`, `serve`, `waiting`, `serve_all`)

* **`add(code: str, is_vip: bool = False) -> bool`**
  * **Input:** `code` là chuỗi mã khách hàng (ví dụ `"V1"`, `"T1"`), `is_vip` là cờ boolean (`True` cho khách VIP / TikiNOW, mặc định `False` cho khách thường).
  * **Output:** Trả về `True` nếu thêm thành công vào cuối hàng tương ứng; trả về `False` nếu `code` đã tồn tại trong hệ thống chờ hiện tại (không thêm trùng).
* **`serve() -> str | None`**
  * **Input:** Không có tham số đầu vào (thao tác trên trạng thái nội bộ của hàng chờ).
  * **Output:** Trả về mã khách hàng (`str`) được phục vụ theo quy tắc ưu tiên và giới hạn chuỗi VIP liên tiếp; trả về `None` nếu cả hai hàng đều rỗng.
* **`waiting() -> tuple[int, int]`**
  * **Input:** Không có tham số đầu vào.
  * **Output:** Trả về tuple `(so_vip_cho, so_thuong_cho)` biểu thị số lượng khách VIP và khách thường hiện đang chờ.
* **`serve_all(desk: PriorityDesk) -> list[str]`**
  * **Input:** Đối tượng `desk` thuộc lớp `PriorityDesk`.
  * **Output:** Trả về danh sách (`list[str]`) thứ tự toàn bộ mã khách hàng đã được phục vụ cho đến khi cả hai hàng đều rỗng.

### 5 bẫy dữ liệu & biên cần xử lý

1. **Chỉ có một loại khách (chỉ VIP hoặc chỉ khách thường):** Khi thiếu hẳn một hàng, không thể ép chờ phía còn lại; nếu chỉ có VIP thì phục vụ lần lượt theo FIFO mà không bị kẹt ở ngưỡng `VIP_STREAK`, nếu chỉ có khách thường thì phục vụ lần lượt theo FIFO và giữ bộ đếm chuỗi VIP ở `0`.
2. **Reset biến đếm sau khi phục vụ khách thường:** Sau khi phục vụ 1 khách thường (dù là do đủ `VIP_STREAK` khách VIP liên tiếp hay do không còn khách VIP nào), biến đếm VIP liên tiếp phải được đặt lại về `0` để chu kỳ đếm mới bắt đầu chính xác.
3. **Khách thường đến muộn sau khi đã đủ chuỗi VIP:** Nếu trước đó đã phục vụ đủ `VIP_STREAK` khách VIP liên tiếp nhưng lúc đó chưa có khách thường (hoặc chuỗi chưa được tiêu thụ), thì ngay khi có khách thường trong hàng và `streak >= VIP_STREAK`, lượt `serve()` tiếp theo phải ưu tiên 1 khách thường trước khi tiếp tục chuỗi VIP mới.
4. **Trùng mã khách hàng (kể cả khi đổi `is_vip`):** Mã khách đang chờ không được phép xuất hiện ở cả hai hàng hoặc hai lần trong hàng. Nếu gọi `add(code, ...)` với `code` đang nằm trong hàng chờ (dù truyền `is_vip=True` hay `False`), phải từ chối và trả về `False`.
5. **Hàng rỗng trả về `None` rồi thêm lại & tải lớn (8.000 khách `< 1s`):** Gọi `serve()` khi rỗng trả về `None` mà không làm hỏng trạng thái hàng hoặc bộ đếm; sau đó thêm mới tiếp tục hoạt động bình thường. Với quy mô khoảng 8.000 khách, mọi thao tác `add`/`serve` phải đạt $O(1)$ để tổng thời gian chạy nhỏ hơn nhiều so với 1 giây.

---

## 2. Thiết kế & Bảng điều kiện

### Cấu trúc dữ liệu và thuộc tính bổ sung

* `self.vip: deque[str]`: Hàng đợi FIFO lưu mã khách VIP (`append` ở cuối, `popleft` ở đầu).
* `self.normal: deque[str]`: Hàng đợi FIFO lưu mã khách thường (`append` ở cuối, `popleft` ở đầu).
* `self._seen: set[str]`: Tập hợp lưu các mã khách hiện đang chờ trong hệ thống để kiểm tra trùng mã trong $O(1)$ khi `add()` và loại bỏ trong $O(1)$ khi `serve()`.
* `self._vip_streak: int`: Biến nguyên đếm số khách VIP đã được phục vụ liên tiếp kể từ lần phục vụ khách thường gần nhất (khởi tạo `0`).
* Hằng số cấu hình `VIP_STREAK = 3`: Số lượng khách VIP tối đa phục vụ liên tiếp trước khi nhường 1 lượt cho khách thường (nếu có khách thường chờ).

### Bảng điều kiện cho `serve()`

Giả sử `VIP_STREAK = 3`:

| Trạng thái `vip` | Trạng thái `normal` | Điều kiện `_vip_streak` | Khách được chọn (`popleft`) | Cập nhật `_vip_streak` |
| :--- | :--- | :--- | :--- | :--- |
| Rỗng | Rỗng | Bất kỳ | Trả về `None` | Giữ nguyên (`0`) |
| Có khách | Có khách | `_vip_streak >= VIP_STREAK` | Từ `normal` | Đặt về `0` |
| Có khách | Có khách | `_vip_streak < VIP_STREAK` | Từ `vip` | Tăng thêm `1` |
| Có khách | Rỗng | Bất kỳ | Từ `vip` | Tăng thêm `1` |
| Rỗng | Có khách | Bất kỳ | Từ `normal` | Đặt về `0` |

---

## 3. Chạy tay từng bước

### Trường hợp A: Ví dụ mục 2.4 (`VIP_STREAK = 3`)

Giả sử thêm theo thứ tự: VIP `V1, V2, V3, V4, V5` và khách thường `T1, T2`.
Trạng thái ban đầu trước khi gọi `serve()`:
* `vip = deque(['V1', 'V2', 'V3', 'V4', 'V5'])`
* `normal = deque(['T1', 'T2'])`
* `_vip_streak = 0`

| Lượt | Điều kiện xét | Phục vụ | `_vip_streak` sau lượt | `vip` còn lại | `normal` còn lại |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `streak (0) < 3`, có VIP | `V1` | `1` | `['V2', 'V3', 'V4', 'V5']` | `['T1', 'T2']` |
| 2 | `streak (1) < 3`, có VIP | `V2` | `2` | `['V3', 'V4', 'V5']` | `['T1', 'T2']` |
| 3 | `streak (2) < 3`, có VIP | `V3` | `3` | `['V4', 'V5']` | `['T1', 'T2']` |
| 4 | `streak (3) >= 3` và có `normal` | `T1` | `0` | `['V4', 'V5']` | `['T2']` |
| 5 | `streak (0) < 3`, có VIP | `V4` | `1` | `['V5']` | `['T2']` |
| 6 | `streak (1) < 3`, có VIP | `V5` | `2` | `[]` | `['T2']` |
| 7 | Chỉ còn `normal` | `T2` | `0` | `[]` | `[]` |
| 8 | Cả hai rỗng | `None` | `0` | `[]` | `[]` |

Kết quả `serve_all`: `['V1', 'V2', 'V3', 'T1', 'V4', 'V5', 'T2']`.

### Trường hợp B: Bẫy 3 — Khách thường đến muộn sau khi đã đủ chuỗi VIP

Giả sử thêm `V1, V2, V3, V4` (chưa có khách thường):
* Lượt 1–3: phục vụ `V1`, `V2`, `V3` $\rightarrow$ `_vip_streak = 3`, `vip` còn `['V4']`, `normal` rỗng.
* Lúc này `add("T1", is_vip=False)` được gọi $\rightarrow$ `normal` trở thành `['T1']`.
* Lượt 4 (`serve()`): vì `_vip_streak == 3` (`>= VIP_STREAK`) và `normal` không rỗng, hệ thống chọn **`T1`** trước `V4`, rồi reset `_vip_streak = 0`.
* Lượt 5 (`serve()`): chọn **`V4`**, `_vip_streak = 1`.

---

## 4. So sánh `deque` vs `list`

* **Với `collections.deque`:**
  * Thêm cuối bằng `append()` tốn $O(1)$, lấy đầu bằng `popleft()` tốn $O(1)$ vì `deque` được tổ chức dạng các khối liên kết hai chiều (doubly-linked blocks), chỉ cập nhật con trỏ đầu/cuối mà không dịch chuyển phần tử.
  * Khi phục vụ $n$ khách, tổng chi phí lấy đầu hàng là $n \times O(1) = O(n)$.
* **Với `list` dùng `pop(0)`:**
  * Mỗi lần gọi `list.pop(0)` phải dịch toàn bộ $k - 1$ phần tử còn lại sang trái một vị trí, tốn $O(k)$ cho một lần thao tác.
  * Khi thực hiện `pop(0)` lặp lại $n$ lần trên hàng kích thước $n$, tổng số phép dịch chuyển tỉ lệ với $\sum_{k=1}^{n} k = \frac{n(n+1)}{2}$, dẫn đến độ phức tạp toàn trình $O(n^2)$. Với 8.000 phần tử trở lên, độ trễ của `list.pop(0)` tăng theo bậc hai rõ rệt so với `deque.popleft()`.

---

## 5. Mở rộng quy tắc (`5 VIP rồi 2 khách thường`)

Để mở rộng sang quy tắc **"phục vụ tối đa `VIP_STREAK` khách VIP liên tiếp, sau đó phục vụ liên tiếp tối đa `NORMAL_BURST` khách thường (nếu có) rồi lặp lại"**, ta cấu hình tham số và theo dõi thêm bộ đếm lượt khách thường liên tiếp:

* **Hằng số cấu hình:**
  * `VIP_STREAK = 5`
  * `NORMAL_BURST = 2`
* **Trạng thái bổ sung:**
  * `self._normal_streak: int = 0` (số khách thường đã phục vụ liên tiếp trong đợt nhường hiện tại).
* **Nguyên tắc điều phối:**
  * Nếu đang trong đợt ưu tiên khách thường (`0 < self._normal_streak < NORMAL_BURST`) và `self.normal` còn khách: tiếp tục `popleft()` từ `self.normal` và tăng `self._normal_streak += 1`; khi đạt `NORMAL_BURST` hoặc `self.normal` hết khách thì reset cả `_vip_streak = 0` và `_normal_streak = 0`.
  * Nếu `self._vip_streak >= VIP_STREAK` và `self.normal` có khách: `popleft()` từ `self.normal`, đặt `_normal_streak = 1`, `_vip_streak = 0`.
  * Ngược lại nếu `self.vip` có khách: `popleft()` từ `self.vip`, tăng `_vip_streak += 1`, đặt `_normal_streak = 0`.
  * Nếu chỉ còn `self.normal` có khách: `popleft()` từ `self.normal`, reset `_vip_streak = 0`.

Nhờ tách biệt hằng số `VIP_STREAK` và `NORMAL_BURST`, việc đổi quy tắc chỉ cần chỉnh tham số cấu hình mà không phải sửa lại toàn bộ cấu trúc điều phối.

---

## 6. Bảng bộ test (≥ 6 ca)

| STT | Kịch bản / Bẫy kiểm thử | Input tóm tắt | Kết quả mong đợi (tính tay) | Kết quả thực tế |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Quy tắc chuẩn & giới hạn chuỗi VIP | `V1..V5`, `T1, T2`; gọi `serve_all` | `['V1', 'V2', 'V3', 'T1', 'V4', 'V5', 'T2']` | Khớp |
| 2 | Bẫy 1 — Chỉ có khách VIP | `add("V1", True)`, `add("V2", True)`, `add("V3", True)`, `add("V4", True)`; `serve_all` | `['V1', 'V2', 'V3', 'V4']` | Khớp |
| 3 | Bẫy 1 — Chỉ có khách thường | `add("T1", False)`, `add("T2", False)`, `add("T3", False)`; `serve_all` | `['T1', 'T2', 'T3']` | Khớp |
| 4 | Bẫy 2 & 3 — Đủ chuỗi VIP rồi khách thường đến muộn | `V1..V4` $\rightarrow$ `serve()` 3 lần $\rightarrow$ `add("T1", False)` $\rightarrow$ `serve()` 2 lần | Lượt 4 trả `'T1'`, lượt 5 trả `'V4'` | Khớp |
| 5 | Bẫy 4 — Trùng mã kể cả khi đổi `is_vip` | `add("C1", True)` $\rightarrow$ `True`; `add("C1", False)` $\rightarrow$ `False`; `add("C1", True)` $\rightarrow$ `False` | `True`, `False`, `False`; `waiting() == (1, 0)` | Khớp |
| 6 | Bẫy 5 — Hàng rỗng trả `None` rồi thêm lại | `serve()` khi rỗng $\rightarrow$ `None`; `add("V1", True)`; `serve()` $\rightarrow$ `'V1'` | `None`, sau đó `'V1'` | Khớp |
| 7 | Bẫy 5 — Hiệu năng tải lớn (8.000 khách) | `add` 4.000 VIP + 4.000 thường, gọi `serve_all` | Độ dài 8.000, thời gian chạy `< 1s` | Khớp |

---

## 7. Độ phức tạp

Gọi $v$ là số khách VIP đang chờ và $t$ là số khách thường đang chờ:

| Hàm / Phương thức | Độ phức tạp thời gian | Độ phức tạp không gian phụ | Ghi chú |
| :--- | :--- | :--- | :--- |
| `add(code, is_vip)` | $O(1)$ trung bình | $O(1)$ | Tra cứu/thêm trên `set` và `deque.append()` |
| `serve()` | $O(1)$ trung bình | $O(1)$ | `deque.popleft()` và `set.discard()` không duyệt hàng |
| `waiting()` | $O(1)$ | $O(1)$ | `len(deque)` là thao tác $O(1)$ |
| `serve_all(desk)` | $O(v + t)$ | $O(v + t)$ | Gọi `serve()` $v + t$ lần và lưu $v + t$ mã vào danh sách kết quả |