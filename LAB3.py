from time import perf_counter

IDLE = "Ожидание"
SOAK = "Замачивание"
WASH = "Стирка"
RINSE = "Полоскание"
SPIN = "Отжим"
DONE = "Завершено"
ERROR = "Ошибка"

EVENTS = ("start", "timer", "error", "reset")


def next_state(state, event):
    #Единая функция переходов контроллера стиральной машины.
    transitions = {
        (IDLE, "start"): SOAK,
        (SOAK, "timer"): WASH,
        (WASH, "timer"): RINSE,
        (RINSE, "timer"): SPIN,
        (SPIN, "timer"): DONE,
        (DONE, "reset"): IDLE,
        (ERROR, "reset"): IDLE,
    }
    if event == "error" and state in (SOAK, WASH, RINSE, SPIN):
        return ERROR
    return transitions.get((state, event), state)


class MooreMachine:
    #Автомат Мура: выход определяется только текущим состоянием.
    OUTPUTS = {
        IDLE: "Ожидание команды запуска.",
        SOAK: "Замачивание белья.",
        WASH: "Основная стирка.",
        RINSE: "Полоскание белья.",
        SPIN: "Отжим белья.",
        DONE: "Цикл завершён. Можно извлечь бельё.",
        ERROR: "Ошибка! Требуется проверка и сброс.",
    }

    def __init__(self):
        self.state = IDLE

    def get_output(self):
        return self.OUTPUTS[self.state]

    def process(self, event):
        old_state = self.state
        self.state = next_state(self.state, event)
        return (f"Событие: {event}; состояние: {old_state} -> {self.state}; "
                f"выход: {self.get_output()}")


class MealyMachine:
    """Автомат Мили: выход формируется при переходе по входному событию."""
    def __init__(self):
        self.state = IDLE

    def process(self, event):
        old_state = self.state
        self.state = next_state(self.state, event)
        if self.state == ERROR and old_state != ERROR:
            action = "Аварийная остановка программы."
        elif self.state == DONE and old_state == SPIN:
            action = "Цикл стирки завершён."
        elif self.state != old_state:
            action = f"Переход: {old_state} -> {self.state}."
        else:
            action = "Состояние не изменилось: событие неприменимо."
        return f"Событие: {event}; {action}"


class TuringMachine:
    #Одноленточная машина Тьюринга, обрабатывающая строку событий.

    #Вход: S = start, T = timer, E = error, R = reset.
    #Каждая входная буква заменяется кодом результата:
    #I=ожидание, A=замачивание, W=стирка, P=полоскание,
    #C=отжим, D=завершено, X=ошибка.
    #Каретка движется вправо; на пустом символе машина останавливается.
    
    BLANK = "_"
    INPUT_EVENTS = {"S": "start", "T": "timer", "E": "error", "R": "reset"}
    OUTPUT_CODES = {
        IDLE: "I", SOAK: "A", WASH: "W", RINSE: "P",
        SPIN: "C", DONE: "D", ERROR: "X",
    }
    CODE_NAMES = {
        "I": "ожидание", "A": "замачивание", "W": "стирка",
        "P": "полоскание", "C": "отжим", "D": "завершено", "X": "ошибка",
    }

    def __init__(self):
        self.state = IDLE
        self.tape = []
        self.head = 0
        self.steps = 0

    def run(self, event_string):
        invalid = sorted(set(event_string) - set(self.INPUT_EVENTS))
        if invalid:
            raise ValueError("Недопустимые символы: " + ", ".join(invalid))
        self.tape = list(event_string) + [self.BLANK]
        self.head = 0
        self.state = IDLE
        self.steps = 0
        trace = []

        while self.tape[self.head] != self.BLANK:
            symbol = self.tape[self.head]
            event = self.INPUT_EVENTS[symbol]
            old_state = self.state
            self.state = next_state(self.state, event)
            output_symbol = self.OUTPUT_CODES[self.state]
            self.tape[self.head] = output_symbol
            self.steps += 1
            trace.append((self.steps, symbol, event, old_state,
                          self.state, output_symbol))
            self.head += 1

        return "".join(self.tape[:self.head]), trace


def print_demo():

    events = ["start", "timer", "timer", "timer", "timer", "reset"]

    print("\n1. Проверка автомата Мура")
    moore = MooreMachine()
    print("Начальное состояние:", moore.state)
    print("Выход:", moore.get_output())
    for event in events:
        print(moore.process(event))

    print("\n2. Проверка автомата Мили")
    mealy = MealyMachine()
    for event in events:
        print(mealy.process(event))

    print("\n3. Проверка машины Тьюринга")
    # S T T T T R: запуск, четыре этапа по таймеру, сброс.
    tm = TuringMachine()
    result, trace = tm.run("STTTTR")
    print("Входная лента: STTTTR")
    print("Лента после работы:", result)
    print("Трассировка:")
    for step, symbol, event, old, new, code_symbol in trace:
        print(f"  Шаг {step}: {symbol} ({event}), {old} -> {new}, "
              f"запись {code_symbol}")
    print("Коды результата:", ", ".join(
        f"{symbol} — {name}"
        for symbol, name in tm.CODE_NAMES.items()))


def benchmark(repetitions=10_000):
    #Сравнивает обработку одинаковой последовательности событий.
    sequence = ["start", "timer", "timer", "timer", "timer", "reset"] * repetitions

    moore = MooreMachine()
    start = perf_counter()
    for event in sequence:
        moore.process(event)
        moore.get_output()
    moore_time = perf_counter() - start

    mealy = MealyMachine()
    start = perf_counter()
    for event in sequence:
        mealy.process(event)
    mealy_time = perf_counter() - start

    print("\n4. Сравнение производительности")
    print(f"Количество событий: {len(sequence):,}".replace(",", " "))
    print(f"Время автомата Мура: {moore_time:.6f} сек.")
    print(f"Время автомата Мили: {mealy_time:.6f} сек.")
    if moore_time < mealy_time:
        print("В этом запуске быстрее автомат Мура.")
    elif mealy_time < moore_time:
        print("В этом запуске быстрее автомат Мили.")
    else:
        print("В этом запуске времена практически одинаковы.")
    print("Примечание: результат зависит от компьютера и нагрузки; "
          "повторите тест несколько раз.")


def interactive_mode():
    #Позволяет вручную проверить работу автомата Мура.
    print("\nИнтерактивная проверка. Команды: start, timer, error, reset, exit")
    machine = MooreMachine()
    while True:
        event = input("Событие: ").strip().lower()
        if event == "exit":
            break
        if event not in EVENTS:
            print("Неизвестная команда. Допустимо: start, timer, error, reset, exit.")
            continue
        print(machine.process(event))


if __name__ == "__main__":
    print_demo()
    benchmark()
