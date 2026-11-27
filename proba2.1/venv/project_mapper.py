import os
import sys
import subprocess
import shutil
import tempfile
import datetime
import time
import stat
import ctypes

class SystemInterface:
    def __init__(self):
        self.temp_dir = tempfile.gettempdir()
        self.log_name = f"scan_debug_{int(time.time())}.log"
        self.crash_name = f"crash_tape_{int(time.time())}.err"
        self.temp_log_path = os.path.join(self.temp_dir, self.log_name)
        self.temp_crash_path = os.path.join(self.temp_dir, self.crash_name)
        self.final_log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
        self.is_gui_mode = "--gui-mode" in sys.argv

    def _timestamp(self):
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

    def show_alert(self, title, message, is_error=False):
        icon = 0x10 if is_error else 0x40
        try:
            ctypes.windll.user32.MessageBoxW(0, message, title, icon | 0x0)
        except:
            pass

    def ask_view_mode(self):
        try:
            STD_OUTPUT_HANDLE = -11
            console_handle = ctypes.windll.kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
            ctypes.windll.kernel32.SetConsoleTitleW("Project Mapper - Select View")
            
            print("\nSelect View Mode:")
            print("1. Tree View (Hierarchy with Icons)")
            print("2. Table View (Columns)")
            print("3. Detail View (Full Info)")
            print("4. Simple View (Path Only)")
            choice = input("\nEnter 1-4: ").strip()
            
            if choice == "1": return "tree"
            if choice == "2": return "table"
            if choice == "3": return "detail"
            if choice == "4": return "simple"
            return "tree"
        except:
            return "tree"

    def log(self, message):
        entry = f"[{self._timestamp()}] [INFO] {message}\n"
        try:
            with open(self.temp_log_path, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception:
            pass
        if not self.is_gui_mode: 
            print(message)

    def log_error(self, message):
        entry = f"[{self._timestamp()}] [ERROR] {message}\n"
        try:
            with open(self.temp_crash_path, "a", encoding="utf-8") as f:
                f.write(entry)
            with open(self.temp_log_path, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception:
            pass

    def finalize_logs(self):
        target_dir = os.path.dirname(os.path.abspath(__file__))
        if not os.access(target_dir, os.W_OK):
             return self.temp_log_path

        if not os.path.exists(self.final_log_dir):
            try:
                os.makedirs(self.final_log_dir)
            except OSError:
                return self.temp_log_path

        final_log_path = os.path.join(self.final_log_dir, self.log_name)
        final_crash_path = os.path.join(self.final_log_dir, self.crash_name)

        try:
            if os.path.exists(self.temp_log_path):
                shutil.move(self.temp_log_path, final_log_path)
            if os.path.exists(self.temp_crash_path):
                shutil.move(self.temp_crash_path, final_crash_path)
                with open(final_log_path, "a", encoding="utf-8") as f_log:
                    with open(final_crash_path, "r", encoding="utf-8") as f_crash:
                        f_log.write("\n=== CRASH TAPE MERGE ===\n")
                        f_log.write(f_crash.read())
            return final_log_path
        except Exception:
            return self.temp_log_path

class BlackBoxWrapper:
    def __init__(self, interface):
        self.interface = interface

    def launch(self, mode):
        if self.interface.is_gui_mode:
            return True

        current_script = os.path.abspath(__file__)
        env = os.environ.copy()
        
        cmd = [sys.executable, current_script, "--gui-mode", mode]
        
        creation_flags = 0x08000000 if os.name == 'nt' else 0

        try:
            subprocess.Popen(
                cmd,
                stderr=subprocess.PIPE,
                creationflags=creation_flags,
                env=env,
                close_fds=True
            )
            sys.exit(0)
        except Exception as e:
            return False

class FileNode:
    def __init__(self, name, path, is_dir, depth, stats=None):
        self.name = name
        self.path = path
        self.is_dir = is_dir
        self.depth = depth
        self.extension = os.path.splitext(name)[1].lower() if not is_dir else ""
        self.size = 0
        self.permissions = "N/A"
        self.created = 0.0
        self.modified = 0.0
        if stats: self._apply_stats(stats)
        self.icon = self._get_icon()

    def _apply_stats(self, stat_info):
        try:
            self.size = stat_info.st_size
            self.permissions = stat.filemode(stat_info.st_mode)
            self.created = stat_info.st_ctime
            self.modified = stat_info.st_mtime
        except Exception:
            self.size = -1

    def _get_icon(self):
        if self.is_dir: return "📁"
        ext = self.extension
        if ext in ['.py', '.js', '.c', '.cpp', '.java', '.html', '.css', '.php', '.ts']: return "💻"
        if ext in ['.txt', '.md', '.log', '.rst']: return "📝"
        if ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.bmp', '.ico']: return "🖼️"
        if ext in ['.mp3', '.wav', '.ogg', '.flac']: return "🎵"
        if ext in ['.mp4', '.avi', '.mov', '.mkv']: return "🎬"
        if ext in ['.zip', '.rar', '.7z', '.tar', '.gz']: return "📦"
        if ext in ['.exe', '.msi', '.bat', '.sh', '.cmd']: return "⚙️"
        if ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx']: return "📄"
        return "📄"

    def get_readable_size(self):
        if self.is_dir: return "<DIR>"
        if self.size < 0: return "ERR"
        size = float(self.size)
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0: return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"

class ScannerCore:
    def __init__(self, interface, root_path):
        self.interface = interface
        self.root_path = root_path
        self.scanned_count = 0
        self.directories_count = 0

    def scan(self):
        try:
            root_stat = os.stat(self.root_path)
            root_node = FileNode(os.path.basename(self.root_path), self.root_path, True, 0, root_stat)
        except:
            root_node = FileNode(os.path.basename(self.root_path), self.root_path, True, 0)

        stack = [root_node]
        
        while stack:
            current_node = stack.pop()
            yield current_node
            self.scanned_count += 1
            
            if current_node.is_dir:
                try:
                    with os.scandir(current_node.path) as it:
                        children = []
                        for entry in it:
                            try:
                                s = entry.stat()
                                node = FileNode(entry.name, entry.path, entry.is_dir(), current_node.depth + 1, s)
                                children.append(node)
                            except OSError: continue
                        children.sort(key=lambda x: (not x.is_dir, x.name.lower()), reverse=True)
                        stack.extend(children)
                        self.directories_count += 1
                except PermissionError: pass
                except OSError: pass

class ViewEngine:
    def __init__(self, mode="tree"):
        self.mode = mode

    def render_header(self):
        legend = (
            "LEGEND & ICONS:\n"
            "📁 Folder  | 💻 Code   | 📝 Text\n"
            "🖼️ Image   | 🎵 Audio  | 🎬 Video\n"
            "📦 Archive | ⚙️ Exec   | 📄 Doc/File\n"
            "---------------------------------------------------\n"
        )
        if self.mode == "table":
            headers = f"{'Name':<50} | {'Ext':<6} | {'Size':<10} | {'Perms':<10} | {'Modified':<19} | {'Icon'}"
            return f"\n{legend}{headers}\n{'='*115}\n"
        return f"\n{legend}Report Mode: {self.mode.upper()}\n{'='*60}\n"

    def render_node(self, node):
        if self.mode == "tree": return self._render_tree(node)
        elif self.mode == "table": return self._render_table(node)
        elif self.mode == "detail": return self._render_detail(node)
        return self._render_simple(node)

    def _render_tree(self, node):
        indent = "    " * node.depth
        size_info = f" ({node.get_readable_size()})" if not node.is_dir else ""
        return f"{indent}|-- {node.icon} {node.name}{size_info}\n"

    def _render_table(self, node):
        name = (node.name[:47] + '..') if len(node.name) > 47 else node.name
        size_str = node.get_readable_size()
        ext_str = node.extension.replace(".", "")[:5]
        mod_date = datetime.datetime.fromtimestamp(node.modified).strftime('%Y-%m-%d %H:%M:%S')
        return f"{name:<50} | {ext_str:<6} | {size_str:<10} | {node.permissions:<10} | {mod_date:<19} | {node.icon}\n"

    def _render_detail(self, node):
        return (
            f"File: {node.icon} {node.name}\n"
            f"Path: {node.path}\n"
            f"Type: {'Directory' if node.is_dir else 'File'}\n"
            f"Extension: {node.extension}\n"
            f"Size: {node.get_readable_size()} ({node.size} bytes)\n"
            f"Permissions: {node.permissions}\n"
            f"Created: {datetime.datetime.fromtimestamp(node.created)}\n"
            f"Modified: {datetime.datetime.fromtimestamp(node.modified)}\n"
            f"{'-'*60}\n"
        )

    def _render_simple(self, node):
        return f"{node.icon} {node.path}  [{node.get_readable_size()}]\n"

if __name__ == "__main__":
    sys_interface = SystemInterface()
    wrapper = BlackBoxWrapper(sys_interface)
    
    if "--gui-mode" not in sys.argv:
        mode = sys_interface.ask_view_mode()
        wrapper.launch(mode)
    else:
        mode = sys.argv[2] if len(sys.argv) > 2 else "tree"
        
        sys_interface.show_alert("Project Mapper", f"Scanning: {os.path.dirname(os.path.abspath(__file__))}")

        current_script_dir = os.path.dirname(os.path.abspath(__file__))
        scanner = ScannerCore(sys_interface, current_script_dir)
        view_engine = ViewEngine(mode)
        
        report_filename = f"project_map_{int(time.time())}.txt"
        
        report_path = os.path.join(current_script_dir, report_filename)
        file_handle = None
        
        try:
            file_handle = open(report_path, "w", encoding="utf-8")
        except PermissionError:
            desktop = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop') 
            report_path = os.path.join(desktop, report_filename)
            try:
                file_handle = open(report_path, "w", encoding="utf-8")
            except:
                 report_path = os.path.join(tempfile.gettempdir(), report_filename)
                 file_handle = open(report_path, "w", encoding="utf-8")

        try:
            sys_interface.log(f"Scanner Initiated. Mode: {mode}")

            with file_handle:
                file_handle.write(f"Project Map Generated: {sys_interface._timestamp()}\n")
                file_handle.write(f"Root: {current_script_dir}\n")
                file_handle.write(view_engine.render_header())
                
                for node in scanner.scan():
                    if node.path == current_script_dir: continue
                    file_handle.write(view_engine.render_node(node))
            
            sys_interface.finalize_logs()
            sys_interface.show_alert("Scan Complete", f"Done!\n\nFiles: {scanner.scanned_count}\nSaved to: {report_path}")
            
        except Exception as e:
            sys_interface.log_error(f"Critical Failure: {str(e)}")
            log_path = sys_interface.finalize_logs()
            sys_interface.show_alert("Error", f"Script crashed.\nLog saved to: {log_path}", is_error=True)
            sys.exit(1)