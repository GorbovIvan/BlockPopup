import pygame
import random
import math
import sys

# Инициализация
pygame.init()
pygame.mixer.init()

# Настройки экрана
WIDTH, HEIGHT = 1200, 950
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
    'btn_hover': (100, 100, 180)
}

# Шрифты
font_score = pygame.font.Font(None, 74)
font_popup = pygame.font.Font(None, 36)
font_small = pygame.font.Font(None, 28)

# --- ИГРОВЫЕ ПЕРЕМЕННЫЕ ---
score = 0
popups = []  # Список активных поп-апов
click_power = 1  # Сила клика (пока = 1)
popup_spawn_timer = 0
popup_spawn_delay = 60  # Кадров между появлением

# Максимум поп-апов на экране
MAX_POPUPS = 8

# --- КЛАСС ПОП-АПА ---
class Popup:
    def __init__(self):
        # Размеры
        self.width = random.randint(180, 280)
        self.height = random.randint(80, 130)
        # Жизненный цикл (если долго не закрывают — исчезает)
        self.lifetime = 500  # кадров (~5 секунд при 60 FPS)
        self.alive = True
        # Позиция (случайно, но не за границы)
        self.x = random.randint(20, WIDTH - self.width - 20)
        self.y = random.randint(20, HEIGHT - self.height - 20)
        
        # Зона крестика (в правом верхнем углу)
        self.cross_size = 30
        self.cross_x = self.x + self.width - self.cross_size - 5
        self.cross_y = self.y + 5
        self.cross_rect = pygame.Rect(
            self.cross_x, self.cross_y,
            self.cross_size, self.cross_size
        )
        
        # Текст поп-апа (рандомный мусор)
        self.texts = [
            "Купи фистаблс!",
            "Иди в казино",
            "Печеньки",
            "Скидка 50%!",
            "Кликай сюда!",
            "Не пропусти!",
            "Спаси бобра!",
        ]
        self.text = random.choice(self.texts)
        
        # Анимация появления (масштаб)
        self.scale = 0.0
        self.animating = True
        
        # Эффект "дрожания"
        self.shake_offset = (0, 0)
        self.shake_timer = 0
    
    def update(self):
        # Анимация появления
        if self.animating:
            self.scale += 0.1
            if self.scale >= 1.0:
                self.scale = 1.0
                self.animating = False
        
        # Уменьшаем время жизни
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False
        
        # Дрожание (когда жизнь на исходе)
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
        
        # Применяем масштаб и позицию
        w = int(self.width * self.scale)
        h = int(self.height * self.scale)
        x = self.x + (self.width - w) // 2 + self.shake_offset[0]
        y = self.y + (self.height - h) // 2 + self.shake_offset[1]
        
        # Тень
        shadow_rect = pygame.Rect(x + 5, y + 5, w, h)
        pygame.draw.rect(screen, (0, 0, 0, 80), shadow_rect, border_radius=12)
        
        # Основной фон поп-апа
        popup_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, COLORS['popup_bg'], popup_rect, border_radius=12)
        pygame.draw.rect(screen, COLORS['popup_border'], popup_rect, 3, border_radius=12)
        
        # Текст внутри поп-апа (с отступом, чтобы не наезжал на крестик)
        text_surf = font_popup.render(self.text, True, (0, 0, 0))
        text_x = x + 15
        text_y = y + h//2 - text_surf.get_height()//2
        # Если текст длинный - обрезаем
        if text_surf.get_width() > w - 60:
            text_surf = font_small.render(self.text[:20] + "...", True, (0, 0, 0))
        screen.blit(text_surf, (text_x, text_y))
        
        # --- КРЕСТИК (X) ---
        cross_x = x + w - self.cross_size - 8
        cross_y = y + 8
        cross_size = self.cross_size
        
        # Фон крестика (круг)
        mouse_x, mouse_y = pygame.mouse.get_pos()
        is_hover = (cross_x < mouse_x < cross_x + cross_size and 
                   cross_y < mouse_y < cross_y + cross_size)
        
        cross_color = COLORS['cross_hover'] if is_hover else COLORS['cross']
        pygame.draw.circle(screen, cross_color, 
                          (cross_x + cross_size//2, cross_y + cross_size//2), 
                          cross_size//2)
        
        # Сам крестик (белый)
        padding = 8
        pygame.draw.line(screen, (255, 255, 255),
                        (cross_x + padding, cross_y + padding),
                        (cross_x + cross_size - padding, cross_y + cross_size - padding),
                        4)
        pygame.draw.line(screen, (255, 255, 255),
                        (cross_x + cross_size - padding, cross_y + padding),
                        (cross_x + padding, cross_y + cross_size - padding),
                        4)
        
        # Сохраняем координаты крестика для проверки кликов
        self.cross_rect = pygame.Rect(cross_x, cross_y, cross_size, cross_size)
    
    def check_click(self, pos):
        """Проверяет, попал ли клик по крестику"""
        return self.cross_rect.collidepoint(pos)

# --- ФУНКЦИИ ---
def spawn_popup():
    """Создаёт новый поп-ап, если не превышен лимит"""
    if len(popups) < MAX_POPUPS:
        popups.append(Popup())

def draw_ui():
    """Отрисовка интерфейса"""
    # Счет в левом верхнем углу
    score_text = font_score.render(f"$ {score}", True, COLORS['score'])
    screen.blit(score_text, (20, 20))
# --- ГЛАВНЫЙ ЦИКЛ ---
running = True
while running:
    dt = clock.tick(60)  # 60 FPS
    
    # --- ОБРАБОТКА СОБЫТИЙ ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # ЛКМ
            mouse_pos = event.pos
            
            # Проверяем клик по всем поп-апам (с конца, чтобы верхние перекрывали)
            clicked = False
            for popup in reversed(popups):
                if popup.check_click(mouse_pos):
                    # Закрываем поп-ап
                    score += click_power
                    popup.alive = False
                    clicked = True
                    
                    # Звук "закрытия" (писк)
                    try:
                        # Генерация звука через pygame (короткий "бзз")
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
                    
                    break  # Кликнули по одному поп-апу
            
            # Если кликнули в пустоту — ничего не происходит (но можно добавить эффект)
    
    # --- ОБНОВЛЕНИЕ ---
    # Спавн новых поп-апов
    popup_spawn_timer += 1
    if popup_spawn_timer >= popup_spawn_delay:
        popup_spawn_timer = 0
        spawn_popup()
        # Немного рандомизируем задержку
        popup_spawn_delay = random.randint(40, 90)
    
    # Обновляем все поп-апы
    for popup in popups[:]:  # Копия списка для безопасного удаления
        popup.update()
        if not popup.alive:
            popups.remove(popup)
    
    # --- ОТРИСОВКА ---
    screen.fill(COLORS['bg'])
    
    # Рисуем все поп-апы
    for popup in popups:
        popup.draw(screen)
    
    draw_ui()
    
    pygame.display.flip()

pygame.quit()
sys.exit()