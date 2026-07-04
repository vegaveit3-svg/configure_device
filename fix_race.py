# with open('c:/Users/USER/Documents/pdf/pdf_engine.py', 'r', encoding='utf-8') as f:
#     code = f.read()

# rl_old = """    def _read_loop(self):
#         while not self.stop_read and self.serial_port:
#             try:
#                 if self.serial_port.is_open and self.serial_port.in_waiting:"""
# rl_new = """    def _read_loop(self):
#         while not self.stop_read and self.serial_port:
#             if getattr(self, "pause_read", False):
#                 import time
#                 time.sleep(0.1)
#                 continue
#             try:
#                 # if self.serial_port.is_open and self.serial_port.in_waiting:"""
# code = code.replace(rl_old, rl_new)

# sc_old = """    def _send_command(self, cmd, wait_for_response=True, timeout=READ_TIMEOUT, expect_binary=False):
#         if not self._ensure_connected(): return None
#         if not SERIAL_AVAILABLE:
#             self._append_monitor(f"[SIMULATE] Command: {cmd}\\n")
#             return b"OK,SIMULATED\\n"
#         try:"""
# sc_new = """    def _send_command(self, cmd, wait_for_response=True, timeout=READ_TIMEOUT, expect_binary=False):
#         if not self._ensure_connected(): return None
#         if not SERIAL_AVAILABLE:
#             self._append_monitor(f"[SIMULATE] Command: {cmd}\\n")
#             return b"OK,SIMULATED\\n"
#         self.pause_read = True
#         try:"""
# code = code.replace(sc_old, sc_new)

# sc2_old = """            return response
#         except Exception as e:
#             self.toast.show(f"Serial Error: {e}", "error")
#             return None"""
# sc2_new = """            return response
#         except Exception as e:
#             self.toast.show(f"Serial Error: {e}", "error")
#             return None
#         finally:
#             self.pause_read = False"""
# code = code.replace(sc2_old, sc2_new)

# dd_old = """    def _download_data(self):
#         if not self._ensure_connected(): return
#         self._append_activity("Downloading data...", "info")"""
# dd_new = """    def _download_data(self):
#         self.pause_read = True
#         try:
#             self._download_data_inner()
#         finally:
#             self.pause_read = False

#     def _download_data_inner(self):
#         if not self._ensure_connected(): return
#         self._append_activity("Downloading data...", "info")"""
# code = code.replace(dd_old, dd_new)

# with open('c:/Users/USER/Documents/pdf/pdf_engine.py', 'w', encoding='utf-8') as f:
#     f.write(code)
# print("Fix applied.")
