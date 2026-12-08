"""Интерпретатор учебной виртуальной машины (УВМ), вариант №6.

Этап 3: модель памяти, цикл интерпретации,
команды load_const, load_mem, store_mem.
"""

import argparse
import csv
import sys
from typing import Any


MEMORY_SIZE = 1024

OP_LOAD_CONST = 2
OP_LOAD_MEM = 14
OP_STORE_MEM = 6
OP_LT = 11

def decode_instruction(
    data: bytes, offset: int
) -> tuple[dict[str, Any], int]:
    """Декодирует одну команду из машинного кода.

    Args:
        data: Весь бинарный файл.
        offset: Текущая позиция в байтах.

    Returns:
        Кортеж (словарь полей команды, новый offset).
    """
    if offset >= len(data):
        raise ValueError("Неожиданный конец файла")

    first = data[offset]
    opcode = first & 0x0F

    if opcode == OP_LOAD_CONST:
        return _decode_load_const(data, offset)
    if opcode == OP_LOAD_MEM:
        return _decode_load_mem(data, offset)
    if opcode == OP_STORE_MEM:
        return _decode_store_mem(data, offset)
    if opcode == OP_LT:
        return _decode_lt(data, offset)

    raise ValueError(
        f"Неизвестный опкод {opcode} "
        f"по смещению {offset}"
    )


def _decode_load_const(
    data: bytes, offset: int
) -> tuple[dict[str, Any], int]:
    """Декодирует load_const (5 байт)."""
    raw = int.from_bytes(
        data[offset:offset + 5], "little"
    )
    a = raw & 0xF
    b = (raw >> 4) & 0xFFF
    c = (raw >> 16) & 0xFFFFFF
    instr = {
        "op": "load_const",
        "A": a,
        "B": b,
        "C": c,
    }
    return instr, offset + 5


def _decode_load_mem(
    data: bytes, offset: int
) -> tuple[dict[str, Any], int]:
    """Декодирует load_mem (9 байт)."""
    raw = int.from_bytes(
        data[offset:offset + 9], "little"
    )
    a = raw & 0xF
    b = (raw >> 4) & 0xFFFFFF
    c = (raw >> 28) & 0xFFFF
    d = (raw >> 44) & 0xFFFFFF
    instr = {
        "op": "load_mem",
        "A": a,
        "B": b,
        "C": c,
        "D": d,
    }
    return instr, offset + 9


def _decode_store_mem(
    data: bytes, offset: int
) -> tuple[dict[str, Any], int]:
    """Декодирует store_mem (7 байт)."""
    raw = int.from_bytes(
        data[offset:offset + 7], "little"
    )
    a = raw & 0xF
    b = (raw >> 4) & 0xFFFFFF
    c = (raw >> 28) & 0xFFFFFF
    instr = {
        "op": "store_mem",
        "A": a,
        "B": b,
        "C": c,
    }
    return instr, offset + 7


def _decode_lt(
    data: bytes, offset: int
) -> tuple[dict[str, Any], int]:
    """Декодирует lt (12 байт). Пока только чтение."""
    raw = int.from_bytes(
        data[offset:offset + 12], "little"
    )
    a = raw & 0xF
    b = (raw >> 4) & 0xFFFF
    c = (raw >> 20) & 0xFFFFFF
    d = (raw >> 44) & 0xFFFFFF
    e = (raw >> 68) & 0xFFFFFF
    instr = {
        "op": "lt",
        "A": a,
        "B": b,
        "C": c,
        "D": d,
        "E": e,
    }
    return instr, offset + 12


def execute(
    memory: list[int],
    program: bytes,
) -> None:
    """Основной цикл интерпретатора.

    Читает команды из program, декодирует
    и выполняет. Память общая (команды+данные).

    Args:
        memory: Массив памяти УВМ.
        program: Байты машинного кода.
    """
    pc = 0
    while pc < len(program):
        instr, pc = decode_instruction(program, pc)
        op = instr["op"]

        if op == "load_const":
            _exec_load_const(memory, instr)
        elif op == "load_mem":
            _exec_load_mem(memory, instr)
        elif op == "store_mem":
            _exec_store_mem(memory, instr)
        elif op == "lt":
            _exec_lt(memory, instr)


def _exec_load_const(
    memory: list[int], instr: dict[str, Any]
) -> None:
    """Выполняет load_const.

    memory[C] = B (константа).
    """
    const = instr["B"]
    addr = instr["C"]
    _check_addr(addr)
    memory[addr] = const


def _exec_load_mem(
    memory: list[int], instr: dict[str, Any]
) -> None:
    """Выполняет load_mem.

    base = memory[B]
    memory[D] = memory[base + C]
    """
    addr_src = instr["B"]
    offset = instr["C"]
    addr_dst = instr["D"]

    _check_addr(addr_src)
    _check_addr(addr_dst)

    base = memory[addr_src]
    src = base + offset
    _check_addr(src)

    memory[addr_dst] = memory[src]


def _exec_store_mem(
    memory: list[int], instr: dict[str, Any]
) -> None:
    """Выполняет store_mem.

    memory[memory[B]] = memory[C]
    """
    addr_ptr = instr["B"]
    addr_src = instr["C"]

    _check_addr(addr_ptr)
    _check_addr(addr_src)

    dst = memory[addr_ptr]
    _check_addr(dst)

    memory[dst] = memory[addr_src]



def _exec_lt(
    memory: list[int], instr: dict[str, Any]
) -> None:
    """Выполняет lt (меньше).

    left = memory[C]
    right = memory[memory[E] + B]
    memory[D] = 1 если left < right, иначе 0.
    """
    offset = instr["B"]
    addr_left = instr["C"]
    addr_dst = instr["D"]
    addr_base = instr["E"]

    _check_addr(addr_left)
    _check_addr(addr_dst)
    _check_addr(addr_base)

    left = memory[addr_left]
    base = memory[addr_base]
    right_addr = base + offset
    _check_addr(right_addr)
    right = memory[right_addr]

    memory[addr_dst] = 1 if left < right else 0


def _check_addr(addr: int) -> None:
    """Проверяет, что адрес лежит в пределах памяти."""
    if addr < 0 or addr >= MEMORY_SIZE:
        raise ValueError(
            f"Адрес {addr} вне памяти "
            f"(0..{MEMORY_SIZE - 1})"
        )


def dump_memory(
    memory: list[int],
    path: str,
    start: int,
    end: int,
) -> None:
    """Сохраняет дамп памяти в CSV.

    Формат: address,value

    Args:
        memory: Массив памяти.
        path: Путь к файлу дампа.
        start: Начальный адрес (включительно).
        end: Конечный адрес (включительно).
    """
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["address", "value"])
        for addr in range(start, end + 1):
            if 0 <= addr < MEMORY_SIZE:
                writer.writerow([addr, memory[addr]])


def main() -> None:
    """Точка входа интерпретатора."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ (вариант 6)"
    )
    parser.add_argument(
        "program",
        help="Путь к бинарному файлу программы",
    )
    parser.add_argument(
        "dump",
        help="Путь к файлу дампа памяти (CSV)",
    )
    parser.add_argument(
        "start",
        type=int,
        help="Начальный адрес дампа",
    )
    parser.add_argument(
        "end",
        type=int,
        help="Конечный адрес дампа",
    )
    args = parser.parse_args()

    try:
        with open(args.program, "rb") as f:
            program = f.read()
    except OSError as e:
        print(
            f"Ошибка чтения {args.program}: {e}",
            file=sys.stderr,
        )
        sys.exit(1)

    memory = [0] * MEMORY_SIZE

    try:
        execute(memory, program)
    except ValueError as e:
        print(
            f"Ошибка выполнения: {e}",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        dump_memory(
            memory, args.dump, args.start, args.end
        )
    except OSError as e:
        print(
            f"Ошибка записи дампа: {e}",
            file=sys.stderr,
        )
        sys.exit(1)

    print(
        f"Выполнено. Дамп [{args.start}..{args.end}] "
        f"сохранён в {args.dump}"
    )


if __name__ == "__main__":
    main()
