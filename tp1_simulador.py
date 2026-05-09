import os
import random

# -------------------------
# Process class and methods
# -------------------------
class Process:
    def __init__(self, name, code, data, arrival, Ci, Pi):
        self.name = name
        # make a shallow copy so we can modify code lines when extracting labels
        self.code = [line.rstrip() for line in code]
        self.data = dict(data)
        self.acc = 0
        self.pc = 0
        self.arrival = int(arrival)
        self.Ci = int(Ci)
        self.Pi = int(Pi)
        self.deadline = self.arrival + self.Pi
        self.state = "ready"
        self.remaining_time = int(self.Ci)
        self.block_time = 0
        # build labels and clean code lines (remove label prefixes)
        self.labels = self.build_labels()

    def build_labels(self):
        labels = {}
        for i, instr in enumerate(self.code):
            if ":" in instr:
                parts = instr.split(":", 1)
                label = parts[0].strip()
                rest = parts[1].strip()
                labels[label] = i
                # replace the code line with the remainder after the label
                self.code[i] = rest
        return labels

    def execute_instruction(self, current_time):
        # If PC beyond code, finish
        if self.pc >= len(self.code):
            self.state = "finished"
            return (current_time, self.name, "terminou", self.state)

        instr = self.code[self.pc].strip()
        action = "---"  # default action placeholder

        # Empty instruction (could be label-only line)
        if instr == "":
            action = "---"
            self.pc += 1
            self.remaining_time -= 1
            return (current_time, self.name, action, self.state)

        # Parse instructions
        parts = instr.split()
        op = parts[0].upper()

        if op == "LOAD":
            if len(parts) >= 2:
                var = parts[1]
                self.acc = self.data.get(var, 0)
                action = f"LOAD {var}"
            else:
                action = "LOAD ?"
        elif op == "STORE":
            if len(parts) >= 2:
                var = parts[1]
                self.data[var] = self.acc
                action = f"STORE {var}"
            else:
                action = "STORE ?"
        elif op == "ADD":
            if len(parts) >= 2:
                operand = parts[1]
                if operand.startswith("#"):
                    self.acc += int(operand.replace("#", ""))
                else:
                    self.acc += self.data.get(operand, 0)
                action = f"ADD {operand}"
        elif op == "SUB":
            if len(parts) >= 2:
                operand = parts[1]
                if operand.startswith("#"):
                    self.acc -= int(operand.replace("#", ""))
                else:
                    self.acc -= self.data.get(operand, 0)
                action = f"SUB {operand}"
        elif op == "MULT":
            if len(parts) >= 2:
                operand = parts[1]
                if operand.startswith("#"):
                    self.acc *= int(operand.replace("#", ""))
                else:
                    self.acc *= self.data.get(operand, 0)
                action = f"MULT {operand}"
        elif op == "DIV":
            if len(parts) >= 2:
                operand = parts[1]
                if operand.startswith("#"):
                    val = int(operand.replace("#", ""))
                else:
                    val = self.data.get(operand, 1)
                # avoid division by zero
                if val == 0:
                    action = f"DIV {operand} (ERRO: divisão por 0)"
                else:
                    self.acc //= val
                    action = f"DIV {operand}"
        elif op == "SYSCALL":
            if len(parts) >= 2:
                idx = int(parts[1])
                if idx == 0:
                    self.state = "finished"
                    action = "finalizou"
                elif idx == 1:
                    action = f"imprime {self.acc}"
                    self.state = "blocked"
                    self.block_time = random.randint(1, 3)
                elif idx == 2:
                    self.acc = random.randint(1, 10)
                    action = f"leu {self.acc}"
                    self.state = "blocked"
                    self.block_time = random.randint(1, 3)
                else:
                    action = f"SYSCALL {idx}"
            else:
                action = "SYSCALL ?"
        elif op == "BRPOS":
            if len(parts) >= 2:
                label = parts[1]
                if self.acc > 0:
                    target = self.labels.get(label, None)
                    if target is not None:
                        self.pc = target
                        return (current_time, self.name, f"salto BRPOS -> {label}", self.state)
                    else:
                        action = f"BRPOS {label} (label não encontrado)"
                else:
                    action = f"BRPOS {label} (condição falsa)"
        elif op == "BRZERO":
            if len(parts) >= 2:
                label = parts[1]
                if self.acc == 0:
                    target = self.labels.get(label, None)
                    if target is not None:
                        self.pc = target
                        return (current_time, self.name, f"salto BRZERO -> {label}", self.state)
                    else:
                        action = f"BRZERO {label} (label não encontrado)"
                else:
                    action = f"BRZERO {label} (condição falsa)"
        elif op == "BRNEG":
            if len(parts) >= 2:
                label = parts[1]
                if self.acc < 0:
                    target = self.labels.get(label, None)
                    if target is not None:
                        self.pc = target
                        return (current_time, self.name, f"salto BRNEG -> {label}", self.state)
                    else:
                        action = f"BRNEG {label} (label não encontrado)"
                else:
                    action = f"BRNEG {label} (condição falsa)"
        elif op == "BRANY":
            if len(parts) >= 2:
                label = parts[1]
                target = self.labels.get(label, None)
                if target is not None:
                    self.pc = target
                    return (current_time, self.name, f"salto BRANY -> {label}", self.state)
                else:
                    action = f"BRANY {label} (label não encontrado)"
        else:
            action = instr  # unknown instruction: print raw

        # advance pc and consume time
        self.pc += 1
        self.remaining_time -= 1
        return (current_time, self.name, action, self.state)


# -------------------------
# EDF scheduler and simulate
# -------------------------
def edf_scheduler(processes, current_time):
    ready = [p for p in processes if p.state == "ready" and p.arrival <= current_time]
    if not ready:
        return None
    # choose process with earliest absolute deadline
    return min(ready, key=lambda p: p.deadline)


def simulate(processes, max_time=100):
    timeline = []
    for t in range(max_time):
        # unblock processes whose block_time expired
        for p in processes:
            if p.state == "blocked":
                p.block_time -= 1
                if p.block_time <= 0:
                    p.state = "ready"
                    # update deadline relative to current time
                    p.deadline = t + p.Pi

        # check deadlines lost
        for p in processes:
            if p.state != "finished" and t > p.deadline:
                timeline.append((t, p.name, "DEADLINE PERDIDO", "finished"))
                p.state = "finished"

        current = edf_scheduler(processes, t)
        if current:
            current.state = "running"
            result = current.execute_instruction(t)
            if result:
                # ensure action placeholder is not empty
                tempo, nome, acao, estado = result
                acao = acao if str(acao).strip() != "" else "---"
                timeline.append((tempo, nome, acao, current.state))
            # if instruction didn't change state, set back to ready
            if current.state == "running":
                current.state = "ready"
            if current.remaining_time <= 0 and current.state != "finished":
                current.state = "finished"
        else:
            # no ready process at this time
            timeline.append((t, "---", "Nenhum processo executando", "---"))

        # stop early if all processes finished
        if all(p.state == "finished" for p in processes):
            break

    return timeline


# ---------------------------------------
# Parser for program files and loader
# ---------------------------------------
def parse_program_file(path):
    name = None
    arrival = 0
    Ci = 0
    Pi = 0
    code = []
    data = {}
    section = None

    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line == "" or line.startswith("#"):
                continue
            if line.startswith(".name"):
                parts = line.split(None, 1)
                if len(parts) > 1:
                    name = parts[1].strip()
            elif line.startswith(".arrival"):
                parts = line.split()
                if len(parts) > 1:
                    arrival = int(parts[1])
            elif line.startswith(".Ci"):
                parts = line.split()
                if len(parts) > 1:
                    Ci = int(parts[1])
            elif line.startswith(".Pi"):
                parts = line.split()
                if len(parts) > 1:
                    Pi = int(parts[1])
            elif line == ".code":
                section = "code"
            elif line == ".endcode":
                section = None
            elif line == ".data":
                section = "data"
            elif line == ".enddata":
                section = None
            else:
                if section == "code":
                    code.append(line)
                elif section == "data":
                    parts = line.split()
                    if len(parts) >= 2:
                        var = parts[0]
                        try:
                            val = int(parts[1])
                        except ValueError:
                            val = 0
                        data[var] = val

    if name is None:
        name = os.path.splitext(os.path.basename(path))[0]
    # sanity defaults if Ci or Pi not provided
    Ci = Ci if Ci > 0 else max(1, len(code))
    Pi = Pi if Pi > 0 else Ci + arrival
    return Process(name, code, data, arrival, Ci, Pi)


def load_programs_from_folder(folder="programs"):
    procs = []
    if not os.path.isdir(folder):
        return procs
    for fname in sorted(os.listdir(folder)):
        if fname.lower().endswith(".txt"):
            path = os.path.join(folder, fname)
            try:
                p = parse_program_file(path)
                procs.append(p)
            except Exception as e:
                print(f"Erro ao carregar {fname}: {e}")
    return procs


# -------------------------
# Main execution
# -------------------------
if __name__ == "__main__":
    random.seed()  # non-deterministic by default

    # try to load programs from programs/ folder
    processes = load_programs_from_folder("programs")

    # if none found, create example processes (fallback)
    if not processes:
        p1 = Process("P1",
                     ["LOAD var", "ponto1: SUB #1", "SYSCALL 1", "BRPOS ponto1", "SYSCALL 0"],
                     {"var": 3},
                     arrival=0, Ci=5, Pi=7)

        p2 = Process("P2",
                     ["LOAD var", "ADD #2", "SYSCALL 1", "SYSCALL 0"],
                     {"var": 5},
                     arrival=2, Ci=4, Pi=6)

        p3 = Process("P3",
                     ["LOAD var", "loop: SUB #1", "SYSCALL 1", "BRPOS loop", "SYSCALL 0"],
                     {"var": 10},
                     arrival=0, Ci=12, Pi=8)

        processes = [p1, p2, p3]
        print("Nenhum programa .txt encontrado em 'programs/'. Usando processos de exemplo.\n")

    # run simulation
    result = simulate(processes, max_time=200)

    # print tabular output
    print("Tempo | Processo | Ação                     | Estado")
    print("------------------------------------------------------")
    for tempo, proc, acao, estado in result:
        acao = acao if str(acao).strip() != "" else "---"
        print(f"{tempo:<5} | {proc:<8} | {acao:<23} | {estado}")
