VALID_DIRS = {"L", "R", "U", "D"}


def decode_v1(commands: str) -> str:
    """Giải nén bằng đệ quy theo vị trí chỉ số.

    Ý tưởng: Đọc từng phân đoạn từ vị trí hiện tại; khi gặp <số>[...],
    kiểm tra ngoặc khớp, giải nén đệ quy phần bên trong rồi nhân số lần lặp.
    Độ phức tạp: Thời gian O(n + output_len), không gian phụ O(d) (d là độ sâu lồng).
    """
    if not isinstance(commands, str):
        raise ValueError("Chuỗi lệnh không hợp lệ")
    if commands == "":
        return ""

    n = len(commands)

    def _parse(idx: int, expect_closing: bool) -> tuple[str, int]:
        out: list[str] = []
        i = idx

        while i < n:
            ch = commands[i]

            if ch in VALID_DIRS:
                out.append(ch)
                i += 1
            elif ch == "]":
                if not expect_closing:
                    raise ValueError("Chuỗi lệnh không hợp lệ")
                return "".join(out), i + 1
            elif ch.isdigit():
                # Bắt buộc có ít nhất một chữ số và số nguyên dương (> 0), theo sau là '['
                num_start = i
                while i < n and commands[i].isdigit():
                    i += 1
                repeat = int(commands[num_start:i])
                if repeat <= 0 or i >= n or commands[i] != "[":
                    raise ValueError("Chuỗi lệnh không hợp lệ")

                inner, next_i = _parse(i + 1, expect_closing=True)
                out.append(inner * repeat)
                i = next_i
            elif ch == "[":
                # Thiếu số nguyên dương hợp lệ ngay trước '['
                raise ValueError("Chuỗi lệnh không hợp lệ")
            else:
                raise ValueError("Chuỗi lệnh không hợp lệ")

        if expect_closing:
            raise ValueError("Chuỗi lệnh không hợp lệ")

        return "".join(out), i

    result, end_idx = _parse(0, expect_closing=False)
    if end_idx != n:
        raise ValueError("Chuỗi lệnh không hợp lệ")
    return result


def decode_v2(commands: str) -> str:
    """Giải nén lặp một lượt bằng ngăn xếp (stack).

    Ý tưởng: Duyệt chuỗi một lần; khi gặp <số>[ thì đẩy (chuỗi_hiện_tại, số_lần_lặp)
    vào stack và reset chuỗi hiện tại; khi gặp ] thì pop và nối chuỗi đã nhân lặp.
    Độ phức tạp: Thời gian O(n + output_len), không gian phụ O(d + output_len).
    """
    if not isinstance(commands, str):
        raise ValueError("Chuỗi lệnh không hợp lệ")
    if commands == "":
        return ""

    stack: list[tuple[str, int]] = []
    current: list[str] = []
    i = 0
    n = len(commands)

    while i < n:
        ch = commands[i]

        if ch in VALID_DIRS:
            current.append(ch)
            i += 1
        elif ch.isdigit():
            num_start = i
            while i < n and commands[i].isdigit():
                i += 1
            repeat = int(commands[num_start:i])
            # Số phải > 0 và bắt buộc đi ngay sau bởi '['
            if repeat <= 0 or i >= n or commands[i] != "[":
                raise ValueError("Chuỗi lệnh không hợp lệ")
            stack.append(("".join(current), repeat))
            current = []
            i += 1
        elif ch == "]":
            if not stack:
                raise ValueError("Chuỗi lệnh không hợp lệ")
            prev_str, repeat = stack.pop()
            expanded = "".join(current) * repeat
            current = [prev_str, expanded]
            i += 1
        else:
            # Bao gồm '[' đứng lẻ không có số hợp lệ phía trước hoặc ký tự lạ
            raise ValueError("Chuỗi lệnh không hợp lệ")

    if stack:
        raise ValueError("Chuỗi lệnh không hợp lệ")

    return "".join(current)


def route_message(commands: str) -> str:
    """Định dạng thông điệp hành trình cho robot bằng decode_v2.

    Ý tưởng: Giải nén an toàn qua decode_v2, bắt ValueError để trả thông báo
    từ chối thống nhất, và cắt còn 12 ký tự đầu kèm '...' nếu dài hơn 12 bước.
    Độ phức tạp: Thời gian O(n + output_len), không gian phụ O(d + output_len).
    """
    try:
        decoded = decode_v2(commands)
    except ValueError:
        return "Từ chối: Chuỗi lệnh không hợp lệ"

    steps = len(decoded)
    if steps > 12:
        return f"{steps} bước: {decoded[:12]}..."
    return f"{steps} bước: {decoded}"