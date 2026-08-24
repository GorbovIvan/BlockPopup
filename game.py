import pygame
import random
import math
import sys
from screeninfo import get_monitors

# --- ПАРАМЕТРЫ СМЕЩЕНИЯ ---
UI_OFFSET_X = 65  # Смещение интерфейса вправо

# Инициализация
pygame.init()
pygame.mixer.init()
m = get_monitors()[0]

# Настройки экрана
WIDTH, HEIGHT = m.width, m.height
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Block Popup!")
clock = pygame.time.Clock()

# Цвета
COLORS = {
    'bg': (55, 55, 55),
    'popup_bg': (191, 191, 191),
    'popup_border': (0, 50, 50),
    'cross': (255, 0, 0),
    'cross_hover': (200, 0, 0),
    'text': (255, 255, 255),
    'score': (0, 255, 100),
    'btn': (70, 70, 120),
    'btn_hover': (100, 100, 180),
    'menu_bg': (30, 30, 45),
    'menu_border': (150, 150, 200),
    'btn_green': (0, 180, 0),
    'btn_green_hover': (0, 220, 0),
    'btn_red': (180, 0, 0),
    'btn_red_hover': (220, 0, 0),
    'node_locked': (80, 80, 80),
    'node_available': (200, 200, 50),
    'node_bought': (50, 200, 50),
    'node_root': (200, 100, 200),
    'line': (100, 100, 150),
}

# Шрифты
font_score = pygame.font.Font(None, 74)
font_popup = pygame.font.Font(None, 36)
font_small = pygame.font.Font(None, 24)
font_title = pygame.font.Font(None, 48)
font_node = pygame.font.Font(None, 20)

# --- ИГРОВЫЕ ПЕРЕМЕННЫЕ ---
score = 0
popups = []
click_power = 1
popup_spawn_timer = 0
popup_spawn_delay = 30

MAX_POPUPS = 10

# --- СИСТЕМА ВОЛН ---
wave_number = 1
popups_in_wave = 20
popups_closed_in_wave = 0
wave_active = True
menu_open = False

auto_close_timer = 0
auto_close_rate = 0

# --- ДЕРЕВО ПРОКАЧКИ ---
class UpgradeNode:
    def __init__(self, id, name, desc, cost, effect, effect_type, 
                 x, y, parent_id=None, requires=None):
        self.id = id
        self.name = name
        self.desc = desc
        self.cost = cost
        self.base_cost = cost
        self.effect = effect
        self.effect_type = effect_type  # 'click_power', 'auto_close', 'max_popups'
        self.x = x
        self.y = y
        self.parent_id = parent_id
        self.requires = requires  # список id, которые нужны для разблокировки
        self.level = 0
        self.max_level = 1  # большинство узлов только 1 уровень
        self.bought = False
        self.available = False
        self.rect = None
        self.radius = 25

# Создаём узлы дерева
nodes = {}

# Корень
nodes['root'] = UpgradeNode(
    'root', 'Power Starter', 'Base power +1',
    5, 1, 'click_power',
    WIDTH//2, 100,
    parent_id=None, requires=[]
)

# Ветка 1: Power Click (сила клика)
nodes['p1'] = UpgradeNode(
    'p1', 'Power Lv.1', 'Click power +1',
    10, 1, 'click_power',
    WIDTH//2 - 250, 200,
    parent_id='root', requires=['root']
)
nodes['p2'] = UpgradeNode(
    'p2', 'Power Lv.2', 'Click power +1',
    20, 1, 'click_power',
    WIDTH//2 - 250, 300,
    parent_id='p1', requires=['p1']
)
nodes['p3'] = UpgradeNode(
    'p3', 'Power Lv.3', 'Click power +2',
    40, 2, 'click_power',
    WIDTH//2 - 250, 400,
    parent_id='p2', requires=['p2']
)
nodes['p4'] = UpgradeNode(
    'p4', 'Power Lv.4', 'Click power +2',
    80, 2, 'click_power',
    WIDTH//2 - 250, 500,
    parent_id='p3', requires=['p3']
)
nodes['p5'] = UpgradeNode(
    'p5', 'Power Lv.5', 'Click power +3',
    160, 3, 'click_power',
    WIDTH//2 - 250, 600,
    parent_id='p4', requires=['p4']
)

# Ветка 2: Auto Closer (авто-закрыватель)
nodes['a1'] = UpgradeNode(
    'a1', 'Auto Lv.1', 'Auto close 0.5/sec',
    15, 0.5, 'auto_close',
    WIDTH//2, 200,
    parent_id='root', requires=['root']
)
nodes['a2'] = UpgradeNode(
    'a2', 'Auto Lv.2', 'Auto close 0.5/sec',
    30, 0.5, 'auto_close',
    WIDTH//2, 300,
    parent_id='a1', requires=['a1']
)
nodes['a3'] = UpgradeNode(
    'a3', 'Auto Lv.3', 'Auto close 1/sec',
    60, 1, 'auto_close',
    WIDTH//2, 400,
    parent_id='a2', requires=['a2']
)
nodes['a4'] = UpgradeNode(
    'a4', 'Auto Lv.4', 'Auto close 1/sec',
    120, 1, 'auto_close',
    WIDTH//2, 500,
    parent_id='a3', requires=['a3']
)
nodes['a5'] = UpgradeNode(
    'a5', 'Auto Lv.5', 'Auto close 2/sec',
    240, 2, 'auto_close',
    WIDTH//2, 600,
    parent_id='a4', requires=['a4']
)

# Ветка 3: More Popups (вместительность)
nodes['m1'] = UpgradeNode(
    'm1', 'Capacity Lv.1', 'Max popups +1',
    12, 1, 'max_popups',
    WIDTH//2 + 250, 200,
    parent_id='root', requires=['root']
)
nodes['m2'] = UpgradeNode(
    'm2', 'Capacity Lv.2', 'Max popups +1',
    24, 1, 'max_popups',
    WIDTH//2 + 250, 300,
    parent_id='m1', requires=['m1']
)
nodes['m3'] = UpgradeNode(
    'm3', 'Capacity Lv.3', 'Max popups +2',
    48, 2, 'max_popups',
    WIDTH//2 + 250, 400,
    parent_id='m2', requires=['m2']
)
nodes['m4'] = UpgradeNode(
    'm4', 'Capacity Lv.4', 'Max popups +2',
    96, 2, 'max_popups',
    WIDTH//2 + 250, 500,
    parent_id='m3', requires=['m3']
)
nodes['m5'] = UpgradeNode(
    'm5', 'Capacity Lv.5', 'Max popups +3',
    192, 3, 'max_popups',
    WIDTH//2 + 250, 600,
    parent_id='m4', requires=['m4']
)

def update_availability():
    """Обновляет доступность узлов"""
    for node_id, node in nodes.items():
        # Корень всегда доступен
        if node_id == 'root':
            node.available = True
            continue
        
        # Проверяем требования
        if node.requires:
            all_bought = all(nodes[req].bought for req in node.requires)
            node.available = all_bought
        else:
            node.available = True

def buy_node(node_id):
    """Покупает узел дерева"""
    global click_power, MAX_POPUPS, auto_close_rate, score
    
    node = nodes[node_id]
    
    if node.bought:
        return False, "Already bought!"
    
    if not node.available:
        return False, "Locked!"
    
    if score < node.cost:
        return False, f"Need ${node.cost}!"
    
    # Покупаем
    score -= node.cost
    node.bought = True
    node.level = 1
    
    # Применяем эффект
    if node.effect_type == 'click_power':
        click_power += node.effect
    elif node.effect_type == 'auto_close':
        auto_close_rate += node.effect
    elif node.effect_type == 'max_popups':
        MAX_POPUPS += int(node.effect)
    
    # Обновляем доступность
    update_availability()
    
    return True, f"OK {node.name} bought!"

def draw_tree():
    """Отрисовывает дерево прокачки"""
    # Рисуем линии (сначала, чтобы были под узлами)
    for node_id, node in nodes.items():
        if node.parent_id and node.parent_id in nodes:
            parent = nodes[node.parent_id]
            # Цвет линии зависит от того, куплен ли родитель
            if parent.bought:
                color = COLORS['node_bought']
            elif parent.available:
                color = COLORS['node_available']
            else:
                color = COLORS['node_locked']
            
            pygame.draw.line(screen, color, 
                           (parent.x, parent.y + parent.radius),
                           (node.x, node.y - node.radius), 3)
    
    # Рисуем узлы
    for node_id, node in nodes.items():
        # Определяем цвет узла
        if node.bought:
            color = COLORS['node_bought']
        elif node.available and score >= node.cost:
            color = COLORS['node_available']
        else:
            color = COLORS['node_locked']
        
        # Если корень, делаем его фиолетовым
        if node_id == 'root':
            color = COLORS['node_root'] if not node.bought else COLORS['node_bought']
        
        # Рисуем круг
        pygame.draw.circle(screen, color, (node.x, node.y), node.radius)
        pygame.draw.circle(screen, (255, 255, 255), (node.x, node.y), node.radius, 2)
        
        # Текст внутри круга (короткое название)
        if node_id == 'root':
            text = "START"
        else:
            text = node.name.split()[0]  # Берём первое слово
            if len(text) > 6:
                text = text[:6]
        
        text_surf = font_node.render(text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=(node.x, node.y - 10))
        screen.blit(text_surf, text_rect)
        
        # Цена под кругом
        if not node.bought and node.available:
            cost_text = font_small.render(f"${node.cost}", True, (200, 200, 100))
        elif not node.bought and not node.available:
            cost_text = font_small.render("LOCKED", True, (150, 80, 80))
        else:
            cost_text = font_small.render("BOUGHT", True, (100, 200, 100))
        
        cost_rect = cost_text.get_rect(center=(node.x, node.y + node.radius + 20))
        screen.blit(cost_text, cost_rect)
        
        # Сохраняем рект для кликов (чуть больше круга)
        node.rect = pygame.Rect(node.x - 30, node.y - 30, 60, 60)

def draw_menu():
    """Отрисовка меню с деревом"""
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(180)
    overlay.fill((0, 0, 0))
    screen.blit(overlay, (0, 0))
    
    # Заголовок
    title = font_title.render(f"Wave {wave_number} complete!", True, (255, 255, 255))
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 10))
    
    # Статистика
    stats_text = font_small.render(f"Money: ${score}  |  Click power: {click_power}  |  Auto: {auto_close_rate:.1f}/sec  |  Max: {MAX_POPUPS}", True, (200, 200, 200))
    screen.blit(stats_text, (WIDTH//2 - stats_text.get_width()//2, 60))
    
    # Рисуем дерево
    draw_tree()
    
    # Кнопка "NEXT WAVE" внизу
    btn_x = WIDTH//2 - 150
    btn_y = HEIGHT - 130
    btn_w = 300
    btn_h = 50
    
    mouse_x, mouse_y = pygame.mouse.get_pos()
    btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
    btn_color = COLORS['btn_red_hover'] if btn_rect.collidepoint(mouse_x, mouse_y) else COLORS['btn_red']
    
    pygame.draw.rect(screen, btn_color, btn_rect, border_radius=10)
    pygame.draw.rect(screen, (255, 255, 255), btn_rect, 2, border_radius=10)
    
    next_text = font_title.render("NEXT WAVE", True, (255, 255, 255))
    screen.blit(next_text, (btn_rect.x + btn_rect.width//2 - next_text.get_width()//2, 
                           btn_rect.y + 8))
    
    global next_wave_button_rect
    next_wave_button_rect = btn_rect

def draw_ui():
    # Смещаем всё на UI_OFFSET_X
    offset = UI_OFFSET_X
    
    score_text = font_score.render(f"$ {score}", True, COLORS['score'])
    screen.blit(score_text, (offset + 20, 20))
    
    progress = popups_closed_in_wave / popups_in_wave
    progress_text = font_small.render(f"Wave {wave_number}: {popups_closed_in_wave}/{popups_in_wave}", True, (255, 255, 255))
    screen.blit(progress_text, (offset + 20, 90))
    
    bar_x, bar_y = offset + 20, 120
    bar_w, bar_h = 300, 20
    pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_w, bar_h), border_radius=10)
    pygame.draw.rect(screen, (0, 200, 0), (bar_x, bar_y, int(bar_w * progress), bar_h), border_radius=10)
    
    power_text = font_small.render(f"Power: {click_power}", True, (200, 200, 200))
    screen.blit(power_text, (offset + 20, 155))
    
    auto_text = font_small.render(f"Auto: {auto_close_rate:.1f}/sec", True, (200, 200, 200))
    screen.blit(auto_text, (offset + 20, 180))
    
    popup_text = font_small.render(f"On screen: {len(popups)}/{MAX_POPUPS}", True, (200, 200, 200))
    screen.blit(popup_text, (offset + 20, 205))

# --- КЛАСС ПОП-АПА ---
class Popup:
    def __init__(self):
        self.width = random.randint(180, 280)
        self.height = random.randint(80, 130)
        self.lifetime = 500
        self.alive = True
        self.x = random.randint(20, WIDTH - self.width - 20)
        self.y = random.randint(20, HEIGHT - self.height - 20)
        
        self.cross_size = 30
        self.cross_x = self.x + self.width - self.cross_size - 5
        self.cross_y = self.y + 5
        self.cross_rect = pygame.Rect(
            self.cross_x, self.cross_y,
            self.cross_size, self.cross_size
        )
        
        self.texts = [
            "Buy stuff!", "Go casino!", "Cookies!",
            "Discount 50%!", "Click here!", "Don't miss!",
            "Save the beaver!",
        ]
        self.text = random.choice(self.texts)
        self.scale = 0.0
        self.animating = True
        self.shake_offset = (0, 0)
        self.shake_timer = 0
    
    def update(self):
        if self.animating:
            self.scale += 0.1
            if self.scale >= 1.0:
                self.scale = 1.0
                self.animating = False
        
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False
        
        if self.lifetime < 60:
            self.shake_timer += 1
            if self.shake_timer > 5:
                self.shake_timer = 0
                self.shake_offset = (
                    random.randint(-3, 3),
                    random.randint(-3, 3)
                )
    
    def draw(self, screen):
        if not self.alive:
            return
        
        w = int(self.width * self.scale)
        h = int(self.height * self.scale)
        x = self.x + (self.width - w) // 2 + self.shake_offset[0]
        y = self.y + (self.height - h) // 2 + self.shake_offset[1]
        
        shadow_rect = pygame.Rect(x + 5, y + 5, w, h)
        pygame.draw.rect(screen, (0, 0, 0, 80), shadow_rect, border_radius=12)
        
        popup_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, COLORS['popup_bg'], popup_rect, border_radius=12)
        pygame.draw.rect(screen, COLORS['popup_border'], popup_rect, 3, border_radius=12)
        
        text_surf = font_popup.render(self.text, True, (0, 0, 0))
        text_x = x + 15
        text_y = y + h//2 - text_surf.get_height()//2
        if text_surf.get_width() > w - 60:
            text_surf = font_small.render(self.text[:20] + "...", True, (0, 0, 0))
        screen.blit(text_surf, (text_x, text_y))
        
        cross_x = x + w - self.cross_size - 8
        cross_y = y + 8
        cross_size = self.cross_size
        
        mouse_x, mouse_y = pygame.mouse.get_pos()
        is_hover = (cross_x < mouse_x < cross_x + cross_size and 
                   cross_y < mouse_y < cross_y + cross_size)
        
        cross_color = COLORS['cross_hover'] if is_hover else COLORS['cross']
        pygame.draw.circle(screen, cross_color, 
                          (cross_x + cross_size//2, cross_y + cross_size//2), 
                          cross_size//2)
        
        padding = 8
        pygame.draw.line(screen, (255, 255, 255),
                        (cross_x + padding, cross_y + padding),
                        (cross_x + cross_size - padding, cross_y + cross_size - padding),
                        4)
        pygame.draw.line(screen, (255, 255, 255),
                        (cross_x + cross_size - padding, cross_y + padding),
                        (cross_x + padding, cross_y + cross_size - padding),
                        4)
        
        self.cross_rect = pygame.Rect(cross_x, cross_y, cross_size, cross_size)
    
    def check_click(self, pos):
        return self.cross_rect.collidepoint(pos)

# --- ФУНКЦИИ ---
def spawn_popup():
    if not wave_active:
        return
    
    if len(popups) < MAX_POPUPS:
        popups.append(Popup())

def start_next_wave():
    global wave_active, menu_open, wave_number, popups_closed_in_wave, popups
    
    wave_active = True
    menu_open = False
    wave_number += 1
    popups_closed_in_wave = 0
    popups.clear()

# --- ГЛАВНЫЙ ЦИКЛ ---
running = True
next_wave_button_rect = None

# Начальная инициализация доступности
update_availability()

while running:
    dt = clock.tick(60)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = event.pos
            
            if menu_open:
                # Проверяем клик по узлам дерева
                clicked_node = False
                for node_id, node in nodes.items():
                    if node.rect and node.rect.collidepoint(mouse_pos):
                        if node.available and not node.bought:
                            success, msg = buy_node(node_id)
                        clicked_node = True
                        break
                
                # Если не по узлу, проверяем кнопку NEXT WAVE
                if not clicked_node and next_wave_button_rect and next_wave_button_rect.collidepoint(mouse_pos):
                    start_next_wave()
            else:
                # Волна активна - проверяем клики по поп-апам
                for popup in reversed(popups):
                    if popup.check_click(mouse_pos):
                        score += click_power
                        popup.alive = False
                        popups_closed_in_wave += 1
                        
                        try:
                            sample_rate = 22050
                            duration = 0.05
                            frames = int(duration * sample_rate)
                            arr = []
                            for i in range(frames):
                                val = int(32767 * (1 - i/frames) * 0.5)
                                arr.append([val, val])
                            sound = pygame.sndarray.make_sound(arr)
                            sound.play()
                        except:
                            pass
                        
                        if popups_closed_in_wave >= popups_in_wave:
                            wave_active = False
                            menu_open = True
                            # Обновляем доступность дерева
                            update_availability()
                        
                        break
    
    if wave_active:
        popup_spawn_timer += 1
        if popup_spawn_timer >= popup_spawn_delay:
            popup_spawn_timer = 0
            spawn_popup()
            popup_spawn_delay = random.randint(20, 50)
        
        for popup in popups[:]:
            popup.update()
            if not popup.alive:
                popups.remove(popup)
        
        # Авто-закрыватель
        auto_close_timer += 1
        if auto_close_timer >= 60:
            auto_close_timer = 0
            if auto_close_rate > 0 and len(popups) > 0:
                # Закрываем столько поп-апов, сколько позволяет авто-закрыватель
                closes = int(auto_close_rate)
                for _ in range(closes):
                    if len(popups) == 0:
                        break
                    popup_to_close = random.choice(popups)
                    if popup_to_close.alive:
                        score += click_power
                        popup_to_close.alive = False
                        popups_closed_in_wave += 1
                        
                        if popups_closed_in_wave >= popups_in_wave:
                            wave_active = False
                            menu_open = True
                            update_availability()
                            break
    
    screen.fill(COLORS['bg'])
    
    if wave_active:
        for popup in popups:
            popup.draw(screen)
        draw_ui()
    else:
        if not menu_open:
            menu_open = True
    
    if menu_open:
        draw_menu()
    
    pygame.display.flip()

pygame.quit()
sys.exit()