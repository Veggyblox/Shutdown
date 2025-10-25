import pygame
import sys
import platform
import subprocess
import threading
import time
import os

# Safety: default is simulation mode. Set to False to actually execute shutdown commands.
SIMULATE = True

WIDTH, HEIGHT = 480, 240
BG = (30, 30, 30)
BTN_COL = (70, 130, 180)
BTN_HOVER = (100, 160, 210)
TEXT_COL = (240, 240, 240)
CONF_COL = (180, 60, 60)
FPS = 30

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Shutdown System")
font = pygame.font.SysFont(None, 28)
small = pygame.font.SysFont(None, 20)
clock = pygame.time.Clock()

class Button:
    def __init__(self, rect, text, color=BTN_COL):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
    def draw(self, surf):
        mpos = pygame.mouse.get_pos()
        col = BTN_HOVER if self.rect.collidepoint(mpos) else self.color
        pygame.draw.rect(surf, col, self.rect, border_radius=6)
        txt = font.render(self.text, True, TEXT_COL)
        txtr = txt.get_rect(center=self.rect.center)
        surf.blit(txt, txtr)
    def clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)

def get_command(action):
    system = platform.system().lower()
    if system == "windows":
        if action == "shutdown":
            return ["shutdown", "/s", "/t", "0"]
        if action == "restart":
            return ["shutdown", "/r", "/t", "0"]
        if action == "sleep":
            # May require privileges; best-effort
            return ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
    elif system == "darwin":
        if action == "shutdown":
            return ["osascript", "-e", 'tell app "System Events" to shut down']
        if action == "restart":
            return ["osascript", "-e", 'tell app "System Events" to restart']
        if action == "sleep":
            return ["osascript", "-e", 'tell app "System Events" to sleep']
    else:  # assume linux / unix
        if action == "shutdown":
            # Prefer systemctl if available
            return ["systemctl", "poweroff"]
        if action == "restart":
            return ["systemctl", "reboot"]
        if action == "sleep":
            return ["systemctl", "suspend"]
    return None

def run_command(cmd):
    if cmd is None:
        print("No command for this platform/action.")
        return
    if SIMULATE:
        print("[SIMULATION] Would run:", cmd)
        return
    try:
        # Use subprocess.run to execute. If cmd is a string, pass to shell.
        if isinstance(cmd, str):
            subprocess.run(cmd, shell=True)
        else:
            subprocess.run(cmd, check=False)
    except Exception as e:
        print("Failed to execute command:", e)

def confirm_and_execute(action, countdown=5):
    # Modal-like confirmation with countdown
    start = time.time()
    run = True
    while run:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_c:  # cancel with 'c'
                    return
        elapsed = int(time.time() - start)
        remaining = countdown - elapsed
        screen.fill(BG)
        msg = f"Confirm {action.upper()}? Starting in {remaining}s"
        txt = font.render(msg, True, CONF_COL)
        screen.blit(txt, (20, 60))
        sub = small.render("Press 'C' to cancel", True, TEXT_COL)
        screen.blit(sub, (20, 100))
        pygame.display.flip()
        if remaining <= 0:
            run = False
        clock.tick(FPS)
    # execute in separate thread to avoid blocking UI (especially when commands hang)
    def exec_thread():
        cmd = get_command(action)
        run_command(cmd)
    t = threading.Thread(target=exec_thread, daemon=True)
    t.start()

# Buttons layout
pad = 20
btn_w = (WIDTH - pad*4) // 3
btn_h = 70
btn_y = HEIGHT//2 - btn_h//2
btn_shutdown = Button((pad, btn_y, btn_w, btn_h), "Shutdown")
btn_restart = Button((pad*2 + btn_w, btn_y, btn_w, btn_h), "Restart")
btn_sleep = Button((pad*3 + btn_w*2, btn_y, btn_w, btn_h), "Sleep")
btn_exit = Button((WIDTH - 100, HEIGHT - 40, 80, 30), "Exit", color=(100,100,100))

def draw_footer():
    sim_text = "SIMULATION MODE - No real command will run" if SIMULATE else "LIVE MODE - Commands will be executed"
    t = small.render(sim_text, True, TEXT_COL)
    screen.blit(t, (20, HEIGHT - 30))
    hint = small.render("After confirming, press C to cancel during countdown", True, TEXT_COL)
    screen.blit(hint, (20, HEIGHT - 50))

# Main loop
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if btn_shutdown.clicked(event):
            confirm_and_execute("shutdown", countdown=5)
        if btn_restart.clicked(event):
            confirm_and_execute("restart", countdown=5)
        if btn_sleep.clicked(event):
            confirm_and_execute("sleep", countdown=5)
        if btn_exit.clicked(event):
            pygame.quit(); sys.exit()

    screen.fill(BG)
    title = font.render("Shutdown System Controller", True, TEXT_COL)
    screen.blit(title, (20, 20))
    btn_shutdown.draw(screen)
    btn_restart.draw(screen)
    btn_sleep.draw(screen)
    btn_exit.draw(screen)
    draw_footer()
    pygame.display.flip()
    clock.tick(FPS)
