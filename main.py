import sys
import os
import json
import math
import random
import time
import re

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

# =========================================================================
# ⚙️ GLOBAL PLATFORM SPECIFICATIONS & CONFIGURATION
# =========================================================================
KEYWORDS = [
    "SAY", "REMEMBER", "to", "WHEN", "OTHERWISE", "IS", "LOOP", "END", "WAIT", 
    "USE", "BEND", "MATH", "TIME", "ASK", "DUPLICATE", "REPLACE", "ADD", 
    "SUBTRACT", "MULTIPLY", "DIVIDE", "APPEND", "PUT", "BLUEPRINT", "PROPERTY", 
    "SPAWN", "FROM", "LIST", "MAP", "IF", "ELSE", "ELIF", "EXECUTE"
]

CONFIG_FILE = "clearcode_config.json"
variables = {}
blueprints = {}  
imported_modules = set()
main_window_instance = None

def load_platform_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except: pass
    return {"first_use_completed": False}

def save_platform_config(config_data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)
    except: pass

# =========================================================================
# 🚀 CORE ENGINE COMPILER: PARSER & SYSTEM DIAGNOSTIC MATRIX
# =========================================================================
def get_value(val, line_num=0, output_func=None):
    val = str(val).strip()
    if not val: return 0
    if val == "TRUE": return True
    if val == "FALSE": return False
    
    if "." in val and not val.replace('.', '', 1).isdigit():
        try:
            obj_name, prop_name = val.split(".", 1)
            if obj_name in variables and isinstance(variables[obj_name], dict):
                return variables[obj_name].get(prop_name, 0)
        except ValueError: pass

    if val in variables: return variables[val]
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    
    if any(op in val for op in ['+', '-', '*', '/']):
        try:
            working_expr = val
            sorted_vars = sorted(variables.keys(), key=len, reverse=True)
            for var_name in sorted_vars:
                var_val = variables[var_name]
                if not isinstance(var_val, (list, dict)):
                    working_expr = re.sub(rf'\b{re.escape(str(var_name))}\b', str(var_val), working_expr)
            
            computed = eval(working_expr, {"__builtins__": None}, {})
            return float(computed) if '.' in str(computed) else int(computed)
        except Exception:
            if output_func:
                output_func(f"❌ [COMPILER ERROR] Line {line_num}: Math evaluation failed on expression ('{val}').", "#FF3366")
            return 0
    try:
        if '.' in val: return float(val)
        return int(val)
    except ValueError: pass
    return val

def evaluate_condition(left_val, operator, right_val, line_num, output_func):
    l = get_value(left_val, line_num, output_func)
    r = get_value(right_val, line_num, output_func)
    if operator == "IS" or operator == "==": return l == r
    if operator == ">": return l > r
    if operator == "<": return l < r
    return False

def run_engine_interpreter(lines, reporting_console=None, is_fullscreen=False):
    global variables, blueprints, imported_modules
    
    def output_log(text, color="#00FF66"):
        if reporting_console:
            if not is_fullscreen: reporting_console.append_output_text(str(text))
            else: reporting_console.append_output(str(text), color)

    parsed_lines = [line.strip() for line in lines]
    i = 0
    execution_stack = [True] 
    current_blueprint_context = None

    use_bend = False
    use_math = None
    use_time = False

    while i < len(parsed_lines):
        line = parsed_lines[i]
        if not line or line.startswith("#") or line.startswith("//"):
            i += 1; continue
            
        parts = line.split()
        if not parts: i += 1; continue
        cmd = parts[0]

        if cmd.upper() in KEYWORDS and cmd != cmd.upper():
            output_log(f"💡 [AUTOCORRECT] Line {i+1}: Case conversion executed! Fixed '{cmd}' to '{cmd.upper()}'.", "#FF8C00")
            cmd = cmd.upper()
            parts[0] = cmd

        if cmd not in KEYWORDS:
            output_log(f"❌ [SYNTAX ERROR] Line {i+1}: Unrecognized command starter token found ('{cmd}').", "#FF3366")
            i += 1; continue
            
        if cmd == "END":
            if current_blueprint_context: 
                current_blueprint_context = None
            elif len(execution_stack) > 1: 
                execution_stack.pop()
            i += 1; continue
            
        if not execution_stack[-1] and cmd not in ["WHEN", "OTHERWISE", "IF", "ELSE", "ELIF", "END"]:
            i += 1; continue

        try:
            if cmd in ["WHEN", "IF", "ELIF"]:
                match = re.search(r'(\bIS\b|==|>|<)', line)
                if not match:
                    output_log(f"❌ [SYNTAX ERROR] Line {i+1}: Condition block missing verification operators.", "#FF3366")
                    i += 1; continue
                op = match.group(1)
                op_pos = match.start()
                left = line[len(cmd):op_pos].strip()
                right = line[op_pos + len(op):].strip()
                condition_met = evaluate_condition(left, op, right, i+1, output_log)
                
                if cmd == "ELIF":
                    if len(execution_stack) > 1: execution_stack.pop()
                    has_run_before = variables.get("_last_cond", False)
                    execution_stack.append(not has_run_before and condition_met)
                    if condition_met: variables["_last_cond"] = True
                else:
                    execution_stack.append(condition_met)
                    variables["_last_cond"] = condition_met
                i += 1; continue

            elif cmd in ["OTHERWISE", "ELSE"]:
                has_run_before = variables.get("_last_cond", False)
                execution_stack[-1] = not has_run_before
                i += 1; continue

            elif cmd == "EXECUTE":
                target = line[8:].strip().replace('"', '').replace("'", "")
                if target in variables: target = str(variables[target])
                output_log(f"⚡ [EXECUTE BLOCK]: Calling external system operation layer rules...", "#00D9FF")
                os.system(target)

            elif cmd == "USE":
                sub_target = parts[1].upper()
                if sub_target == "BEND":
                    use_bend = True
                elif sub_target == "TIME":
                    use_time = True
                    output_log("🛰️ [SCOPE LINK] Subsystem layer 'TIME' initialized cleanly.", "#00D9FF")
                elif sub_target == "MATH" and len(parts) > 2:
                    use_math = parts[2].upper()
                    output_log(f"🛰️ [SCOPE LINK] Subsystem layer 'MATH.{use_math}' initialized cleanly.", "#00D9FF")
                elif sub_target == "LIST" and len(parts) > 2:
                    variables[parts[2]] = []
                elif sub_target == "MAP" and len(parts) > 2:
                    variables[parts[2]] = {}
                elif sub_target == "BLUEPRINT" and len(parts) > 2:
                    current_blueprint_context = parts[2]
                    blueprints[current_blueprint_context] = {}
                i += 1; continue

            elif cmd == "APPEND":
                to_idx = line.lower().find(" to ")
                val_expr = line[7:to_idx].strip()
                list_target = line[to_idx + 4:].strip()
                if list_target in variables and isinstance(variables[list_target], list):
                    variables[list_target].append(get_value(val_expr, i+1, output_log))

            elif cmd == "PUT":
                into_idx = line.lower().find(" into ")
                key_idx = line.lower().find(" key ")
                val_expr = line[4:into_idx].strip()
                map_target = line[into_idx + 6:key_idx].strip()
                key_name = line[key_idx + 5:].strip().replace('"', '').replace("'", "")
                if map_target in variables and isinstance(variables[map_target], dict):
                    variables[map_target][key_name] = get_value(val_expr, i+1, output_log)

            elif cmd == "PROPERTY":
                to_idx = line.lower().find(" to ")
                prop_name = line[9:to_idx].strip()
                prop_val = line[to_idx + 4:].strip()
                if current_blueprint_context: 
                    blueprints[current_blueprint_context][prop_name] = prop_val

            elif cmd == "SPAWN":
                instance_name = parts[1]
                blueprint_source = parts[3]
                if blueprint_source in blueprints:
                    variables[instance_name] = {}
                    for p_name, p_val in blueprints[blueprint_source].items():
                        variables[instance_name][p_name] = get_value(p_val, i+1, output_log)

            elif cmd == "LOOP":
                loop_var = parts[1]
                target_count = int(get_value(parts[3], i+1, output_log))
                loop_body = []
                depth = 1; j = i + 1
                while j < len(parsed_lines):
                    sub_line = parsed_lines[j]
                    sub_parts = sub_line.split()
                    sub_cmd = sub_parts[0].upper() if sub_parts else ""
                    if sub_cmd in ["LOOP", "WHEN", "IF"]: depth += 1
                    elif sub_cmd == "END": depth -= 1
                    if depth == 0: break
                    loop_body.append(sub_line)
                    j += 1
                for loop_iter in range(target_count):
                    variables[loop_var] = loop_iter + 1
                    run_engine_interpreter(loop_body, reporting_console, is_fullscreen)
                i = j + 1; continue

            elif cmd == "SAY":
                text = line[3:].strip()
                resolved_output = get_value(text, i+1, output_log)
                if isinstance(resolved_output, list): output_log(f"📋 Array LIST: {str(resolved_output)}", "#00FF66")
                elif isinstance(resolved_output, dict): output_log(f"📦 Object MAP: {str(resolved_output)}", "#00FF66")
                else: output_log(resolved_output, "#00FF66")

            elif cmd == "REMEMBER":
                to_idx = line.lower().find(" to ")
                expr = line[9:to_idx].strip()
                name = line[to_idx + 4:].strip()
                
                if use_time:
                    variables[name] = time.strftime("%H:%M:%S") if expr.upper() == "CLOCK" else time.time()
                    use_time = False 
                elif use_math:
                    val = float(get_value(expr, i+1, output_log))
                    if use_math == "SQRT": variables[name] = math.sqrt(val)
                    elif use_math == "RANDOM": variables[name] = random.randint(1, int(val))
                    use_math = None 
                else:
                    raw_val = get_value(expr, i+1, output_log)
                    if use_bend and isinstance(raw_val, (int, float)):
                        variables[name] = -raw_val
                        use_bend = False 
                    else: variables[name] = raw_val

            elif cmd == "ASK":
                var_name = parts[1].strip()
                if reporting_console:
                    collected_data = reporting_console.inject_inline_collab_input(var_name)
                    if collected_data.isdigit(): variables[var_name] = int(collected_data)
                    else:
                        try: variables[var_name] = float(collected_data)
                        except ValueError: variables[var_name] = collected_data
                else:
                    variables[var_name] = ""

            elif cmd == "DUPLICATE":
                src_var = parts[1]
                dest_var = parts[3]
                if src_var in variables: variables[dest_var] = variables[src_var]

            elif cmd == "REPLACE":
                target_str = parts[1].replace('"', '')
                replace_str = parts[3].replace('"', '')
                dest_var = parts[5]
                if dest_var in variables and isinstance(variables[dest_var], str):
                    variables[dest_var] = variables[dest_var].replace(target_str, replace_str)

            elif cmd == "WAIT":
                seconds = float(get_value(parts[1], i+1, output_log))
                loop = QEventLoop()
                QTimer.singleShot(int(seconds * 1000), loop.quit)
                loop.exec()

            elif cmd in ["ADD", "SUBTRACT", "MULTIPLY", "DIVIDE"]:
                val = get_value(parts[1], i+1, output_log)
                target = parts[3]
                if target in variables:
                    curr = get_value(variables[target], i+1, output_log)
                    if cmd == "ADD": variables[target] = curr + val
                    elif cmd == "SUBTRACT": variables[target] = curr - val
                    elif cmd == "MULTIPLY": variables[target] = curr * val
                    elif cmd == "DIVIDE" and val != 0: variables[target] = curr / val
                else: output_log(f"❌ [RUNTIME CORRUPTION] Line {i+1}: Reference target variable '{target}' cannot be verified.", "#FF3366")

        except Exception as err:
            output_log(f"❌ [RUNTIME CRASH] Line {i+1}: Hardware exception trace: {str(err)}", "#FF3366")
        i += 1

# =========================================================================
# 🪐 HIGH-PERFORMANCE BRACKET LOGO ENGINE CANVAS 
# =========================================================================
class ParticleLogoCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(280, 200)
        self.particles = []
        self.target_points = []
        self.animation_factor = 0.0
        self.generate_clearcode_logo_coordinates()
        self.render_timer = QTimer(self)
        self.render_timer.timeout.connect(self.update_physics_frame)
        self.render_timer.start(16)

    def generate_clearcode_logo_coordinates(self):
        for i in range(-50, 50, 4): self.target_points.append(QPointF(60 + abs(i)*0.6, 100 + i))
        for theta in range(40, 320, 6):
            rad = math.radians(theta)
            self.target_points.append(QPointF(140 + 35 * math.cos(rad), 100 + 40 * math.sin(rad)))
        for i in range(-50, 50, 4): self.target_points.append(QPointF(220 - abs(i)*0.6, 100 + i))
        random.seed(time.time())
        for _ in self.target_points:
            angle = random.uniform(0, 2 * math.pi)
            radius = random.uniform(180, 300)
            self.particles.append({
                'current': QPointF(140 + radius * math.cos(angle), 100 + radius * math.sin(angle)),
                'speed': random.uniform(0.03, 0.06), 'size': random.uniform(2.0, 3.5), 'phase': random.uniform(0, 100)
            })

    def update_physics_frame(self):
        if self.animation_factor < 1.0: self.animation_factor += 0.015
        for i, p in enumerate(self.particles):
            if i < len(self.target_points):
                target = self.target_points[i]
                p['current'].setX(p['current'].x() + (target.x() - p['current'].x()) * p['speed'])
                p['current'].setY(p['current'].y() + (target.y() - p['current'].y()) * p['speed'])
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#1F1F2E"), 1))
        painter.setBrush(QBrush(QColor("#09090F")))
        painter.drawRoundedRect(QRect(10, 10, self.width() - 20, self.height() - 20), 6, 6)
        for p in self.particles:
            color = QColor("#00D9FF")
            pulse = math.sin(time.time() * 4 + p['phase']) * 40
            color.setAlpha(int(max(50, min(255, 180 + pulse * self.animation_factor))))
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(p['current'], p['size'], p['size'])

# =========================================================================
# 📟 NATIVE CC INPUT INLINE TERMINAL CONTEXT
# =========================================================================
class TabbedOutputTerminal(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFont(QFont("Consolas", 11))
        self.setStyleSheet("background-color: #0A0A0F; color: #00FF66; border: none; line-height: 22px;")
        self.inline_loop_wait = None
        self.inline_data = ""
        self.prompt_length = 0

    def append_output(self, text, color_hex="#00FF66"):
        self.moveCursor(QTextCursor.MoveOperation.End)
        self.insertHtml(f"<span style='color: {color_hex};'>{text}</span><br>")
        self.moveCursor(QTextCursor.MoveOperation.End)
        QApplication.processEvents()

    def append_output_text(self, text):
        self.moveCursor(QTextCursor.MoveOperation.End)
        self.append(str(text))
        self.moveCursor(QTextCursor.MoveOperation.End)
        QApplication.processEvents()

    def inject_inline_collab_input(self, variable_name):
        self.moveCursor(QTextCursor.MoveOperation.End)
        prompt = f"[ CC Input: {variable_name.upper()} ] ❯ "
        self.insertHtml(f"<span style='color: #00D9FF; font-weight: bold;'>{prompt}</span>")
        self.moveCursor(QTextCursor.MoveOperation.End)
        
        self.prompt_length = len(self.toPlainText())
        self.setReadOnly(False)
        
        self.inline_loop_wait = QEventLoop()
        self.inline_loop_wait.exec()
        
        self.setReadOnly(True)
        full_text = self.toPlainText()
        self.inline_data = full_text[self.prompt_length:].strip()
        
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, len(self.inline_data) + 1)
        cursor.removeSelectedText()
        
        cursor.insertHtml(f"<span style='color: #FFFF00; font-weight: bold;'>{self.inline_data}</span><br>")
        self.moveCursor(QTextCursor.MoveOperation.End)
        
        QApplication.processEvents()
        return self.inline_data

    def keyPressEvent(self, event):
        if not self.isReadOnly():
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.inline_loop_wait:
                    self.inline_loop_wait.quit()
                return
            
            if event.key() == Qt.Key.Key_Backspace:
                if len(self.toPlainText()) <= self.prompt_length:
                    return
                    
            if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up):
                if self.textCursor().position() <= self.prompt_length:
                    return
                    
        super().keyPressEvent(event)

class SyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.rules = []
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#C678DD"))
        fmt.setFontWeight(QFont.Weight.Bold)
        for word in KEYWORDS:
            self.rules.append((QRegularExpression(f"\\b{word}\\b"), fmt))
        str_fmt = QTextCharFormat()
        str_fmt.setForeground(QColor("#98C379"))
        self.rules.append((QRegularExpression('".*"'), str_fmt))
        self.rules.append((QRegularExpression("'.*'"), str_fmt))
        cmt_fmt = QTextCharFormat()
        cmt_fmt.setForeground(QColor("#5C6370"))
        self.rules.append((QRegularExpression("#.*"), cmt_fmt))
        self.rules.append((QRegularExpression("//.*"), cmt_fmt))

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            iterator = pattern.globalMatch(text)
            while iterator.hasNext():
                match = iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), fmt)

# =========================================================================
# 💎 MAIN IDE RUNTIME CORE ENVIRONMENT
# =========================================================================
class IDE(QMainWindow):
    def __init__(self):
        super().__init__()
        global main_window_instance
        main_window_instance = self
        self.setWindowTitle("ClearCode Studio - Definitive Architecture Workspace")
        self.setGeometry(50, 50, 1500, 900)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(main_splitter)

        left_container = QWidget()
        left_container.setFixedWidth(320)
        left_container.setStyleSheet("background-color: #0A0A0F; border-right: 1px solid #1F1F2E;")
        left_layout = QVBoxLayout(left_container)
        self.logo_header_badge = ParticleLogoCanvas(self)
        left_layout.addWidget(self.logo_header_badge)

        self.help_tabs = QTabWidget()
        tab1_pane = QTextEdit()
        tab1_pane.setReadOnly(True)
        tab1_pane.setHtml(
            "<h3>📜 Core Language Law Matrix</h3>"
            "<b>SAY [expr]</b> - Output string or dynamic evaluation block logs.<br>"
            "<b>REMEMBER [val] to [var]</b> - Allocate dynamic system memory register cells.<br>"
            "<b>ASK [var]</b> - Captures inline interactive input forms instantly.<br>"
            "<b>LOOP [idx] COUNT [n] ... END</b> - Run sequence loops on tracked items.<br>"
            "<b>WAIT [sec]</b> - Freezes operational script execution safely without UI lockup.<br>"
            "<b>EXECUTE [command]</b> - Passes direct operational instructions to the OS sub-layer.<br>"
            "<br>"
            "<b>⚙️ Advanced Structures Matrix</b><br>"
            "<b>USE LIST [name]</b> - Declares structural dynamic array stacks.<br>"
            "<b>APPEND [val] to [list]</b> - Pushes data objects onto list parameters.<br>"
            "<b>USE MAP [name]</b> - Allocates structural hashmap key-value dictionaries.<br>"
            "<b>PUT [val] into [map] key [k]</b> - Binds target object values inside keys.<br>"
            "<br>"
            "<b>🏗️ Blueprint Object Framework</b><br>"
            "<b>USE BLUEPRINT [name] ... END</b> - Begins structural component definition arrays.<br>"
            "<b>PROPERTY [trait] to [val]</b> - Implements instance parameters inside components.<br>"
            "<b>SPAWN [obj] FROM [blueprint]</b> - Instantiates full component copies onto the data heap."
        )
        self.help_tabs.addTab(tab1_pane, "📜 Laws")
        left_layout.addWidget(self.help_tabs)

        self.center_tabs = QTabWidget()
        workspace_pane = QWidget()
        work_layout = QVBoxLayout(workspace_pane)
        
        file_actions_bar = QHBoxLayout()
        self.btn_load = QPushButton("📁 Open File")
        self.btn_save = QPushButton("💾 Save Script")
        self.btn_run_normal = QPushButton("▶ Run (Normal View)")
        self.btn_run_normal.setStyleSheet("background-color: #238636; color: white; font-weight: bold;")
        self.btn_run_fullscreen = QPushButton("📟 Run Fullscreen Teleport")
        self.btn_run_fullscreen.setStyleSheet("background-color: #007ACC; color: white; font-weight: bold;")
        
        self.btn_load.clicked.connect(self.load_file_dialog)
        self.btn_save.clicked.connect(self.save_file_dialog)
        self.btn_run_normal.clicked.connect(self.run_project_normal)
        self.btn_run_fullscreen.clicked.connect(self.run_project_fullscreen)
        
        file_actions_bar.addWidget(self.btn_load)
        file_actions_bar.addWidget(self.btn_save)
        file_actions_bar.addWidget(self.btn_run_normal)
        file_actions_bar.addWidget(self.btn_run_fullscreen)
        work_layout.addLayout(file_actions_bar)
        
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 12))
        SyntaxHighlighter(self.editor.document())
        
        self.normal_console = TabbedOutputTerminal()
        
        right_splitter.addWidget(self.editor)
        right_splitter.addWidget(self.normal_console)
        work_layout.addWidget(right_splitter)
        
        self.center_tabs.addTab(workspace_pane, "📝 Workspace Code Editor")
        self.terminal_tab = TabbedOutputTerminal()
        self.center_tabs.addTab(self.terminal_tab, "📟 Live Terminal Screen")

        main_splitter.addWidget(left_container)
        main_splitter.addWidget(self.center_tabs)

        self.setStyleSheet("QMainWindow, QWidget { background-color: #0C0C0F; color: #D4D4D4; } QTextEdit { background-color: #121216; } QPushButton { background-color: #1F1F2A; color: white; }")
        self.editor.clear()

    def load_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Script", "", "ClearCode Files (*.cc)")
        if path:
            with open(path, "r", encoding="utf-8") as f: self.editor.setText(f.read())

    def save_file_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Script", "", "ClearCode Files (*.cc)")
        if path:
            with open(path if path.endswith(".cc") else path+".cc", "w", encoding="utf-8") as f: f.write(self.editor.toPlainText())

    def run_project_normal(self):
        self.normal_console.clear()
        self.normal_console.append_output("▶ Processing lines sequentially through local diagnostic arrays...\n", "#555577")
        run_engine_interpreter(self.editor.toPlainText().split("\n"), reporting_console=self.normal_console, is_fullscreen=False)

    def run_project_fullscreen(self):
        self.terminal_tab.clear()
        self.center_tabs.setCurrentIndex(1)
        self.terminal_tab.append_output("📟 [DIAGNOSTIC RUN] Launching execution pipeline thread routing maps...\n", "#00D9FF")
        run_engine_interpreter(self.editor.toPlainText().split("\n"), reporting_console=self.terminal_tab, is_fullscreen=True)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IDE()
    window.show()
    sys.exit(app.exec())