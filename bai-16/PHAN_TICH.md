# PHÂN TÍCH BÀI 16: GIẢI NÉN CHUỖI LỆNH DI CHUYỂN CHO ROBOT KHO TIKI

---

## 1. Phân tích Input / Output & Các bẫy dữ liệu

### Đặc tả giao diện (`decode_v1`, `decode_v2`, `route_message`)

* **`decode_v1(commands: str) -> str`**
  * **Input:** `commands` (`str`) — chuỗi lệnh nén gồm các ký tự hướng hợp lệ (`L`, `R`, `U`, `D`), chữ số nguyên dương và cặp dấu ngoặc vuông `[...]`.
  * **Output:** Trả về chuỗi hướng (`str`) đã giải nén đầy đủ trong trường hợp hợp lệ (ví dụ `"3[R]U"` $\rightarrow$ `"RRRU"`, `"R2[]L"` $\rightarrow$ `"RL"`, `""` $\rightarrow$ `""`). Báo `ValueError("Chuỗi lệnh không hợp lệ")` nếu sai cú pháp hoặc không phải chuỗi.
* **`decode_v2(commands: str) -> str`**
  * **Input:** `commands` (`str`) — tương tự `decode_v1`.
  * **Output:** Trả về chuỗi hướng (`str`) giải nén đầy đủ giống hệt `decode_v1` trên mọi đầu vào hợp lệ, hoặc báo `ValueError("Chuỗi lệnh không hợp lệ")` nếu đầu vào không hợp lệ.
* **`route_message(commands: str) -> str`**
  * **Input:** `commands` (`str`) — chuỗi lệnh đầu vào gửi tới bộ điều khiển robot.
  * **Output:**
    * Nếu hợp lệ và độ dài chuỗi giải nén $\le 12$: trả về `f"{len(decoded)} bước: {decoded}"` (ví dụ `"9 bước: LRRRLRRRD"`).
    * Nếu hợp lệ và độ dài chuỗi giải nén $> 12$: trả về `f"{len(decoded)} bước: {decoded[:12]}..."` (ví dụ `"20 bước: RRRRRRRRRRRR..."`).
    * Nếu sai cú pháp hoặc gặp lỗi giải nén: trả về `"Từ chối: Chuỗi lệnh không hợp lệ"`.

### Input / Output theo 5 bẫy dữ liệu

| Bẫy | Ví dụ đầu vào | `decode_v1` & `decode_v2` | `route_message` |
| :--- | :--- | :--- | :--- |
| **Bẫy 1 — Số nhiều chữ số, ngoặc rỗng, chuỗi rỗng** | `"10[U]"`, `"R2[]L"`, `""` | `"UUUUUUUUUU"`, `"RL"`, `""` | `"10 bước: UUUUUUUUUU"`, `"2 bước: RL"`, `"0 bước: "` |
| **Bẫy 2 — Ngoặc sai** | `"3[R"`, `"2]R"`, `"R]["` | `ValueError("Chuỗi lệnh không hợp lệ")` | `"Từ chối: Chuỗi lệnh không hợp lệ"` |
| **Bẫy 3 — Số sai chỗ hoặc số 0** | `"[R]"`, `"0[R]"`, `"3R"`, `"2[R]3"` | `ValueError("Chuỗi lệnh không hợp lệ")` | `"Từ chối: Chuỗi lệnh không hợp lệ"` |
| **Bẫy 4 — Ký tự lạ** | `"2[x]"`, `"a"` | `ValueError("Chuỗi lệnh không hợp lệ")` | `"Từ chối: Chuỗi lệnh không hợp lệ"` |
| **Bẫy 5 — Lồng 3.000 tầng** | `"1[1[...1[R]...]]"` (3.000 tầng) | `decode_v2` trả `"R"`; `decode_v1` dễ gặp `RecursionError` | `"1 bước: R"` (chạy nhanh, không báo `RecursionError`) |

---

## 2. Đề xuất hai giải pháp

### Giải pháp 1 (`decode_v1`): Phân tích đệ quy theo chỉ số

* **Ý tưởng:** Duyệt chuỗi từ chỉ số hiện tại; mỗi khi gặp cụm `<số_nguyên_dương>[` thì gọi đệ quy để phân tích và giải nén toàn bộ khối bên trong tới dấu `]` khớp tương ứng, sau đó nhân chuỗi con với số lần lặp. Nếu gặp `]` khi không ở trong khối ngoặc mở, gặp số bằng `0` / số không kèm `[` / `[` thiếu số / ký tự lạ, hàm ném `ValueError("Chuỗi lệnh không hợp lệ")`.
* **Minh họa trên ví dụ mục 1:**
  * `"3[R]U"` $\rightarrow$ giải nén `"R"` nhân `3` được `"RRR"`, nối `"U"` $\rightarrow$ `"RRRU"`.
  * `"2[L3[R]]D"` $\rightarrow$ bên trong lặp `3` lần `"R"` thành `"RRR"`, ghép `"L"` thành `"LRRR"`, nhân `2` thành `"LRRRLRRR"`, nối `"D"` $\rightarrow$ `"LRRRLRRRD"`.
  * `"10[U]"` $\rightarrow$ lặp `10` lần `"U"` $\rightarrow$ `"UUUUUUUUUU"`.
* **Mã giả `decode_v1(commands)`:**

```text
HÀM decode_v1(commands):
    Nếu commands không phải str: báo ValueError("Chuỗi lệnh không hợp lệ")
    Nếu commands rỗng: trả về ""

    HÀM parse(idx, expect_closing):
        out = danh sách rỗng
        i = idx
        n = độ dài commands

        Lặp khi i < n:
            ch = commands[i]
            Nếu ch thuộc {"L", "R", "U", "D"}:
                thêm ch vào out; i += 1
            Ngược lại nếu ch == "]":
                Nếu không expect_closing: báo ValueError
                trả về nối(out), i + 1
            Ngược lại nếu ch là chữ số:
                đọc toàn bộ chữ số liên tiếp thành số nguyên repeat
                Nếu repeat <= 0 hoặc i >= n hoặc commands[i] != "[":
                    báo ValueError
                inner, i = parse(i + 1, expect_closing=True)
                thêm (inner * repeat) vào out
            Ngược lại:
                báo ValueError

        Nếu expect_closing: báo ValueError
        trả về nối(out), i

    result, end_idx = parse(0, expect_closing=False)
    Nếu end_idx != n: báo ValueError
    trả về result