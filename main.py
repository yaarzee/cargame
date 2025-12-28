import cv2
import mediapipe as mp
import pygame
import math
import random
import numpy as np
from supabase import create_client, Client

# ==========================================
# 1. YOUR SUPABASE KEYS (NOW FILLED IN!)
# ==========================================
SUPABASE_URL = "https://uupdbzbqfacuywbiavtb.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InV1cGRiemJxZmFjdXl3YmlhdnRiIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjY5Mzk2MDYsImV4cCI6MjA4MjUxNTYwNn0.nXTGr0qdd-CnlbpJgo2azlYKYeSntp43eFrxCZFlFnY"

# Initialize Cloud Connection
supabase: Client = None
try:
    if "PASTE" not in SUPABASE_URL: 
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("SUCCESS: Connected to Leaderboard!")
    else:
        print("WARNING: Supabase Keys not set. Game will run offline.")
except Exception as e:
    print(f"Connection Error: {e}")

# ==========================================
# GAME SETTINGS
# ==========================================
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700
FPS = 60

# Colors (Neon UI Theme - matching reference image)
C_BG_DARK = (5, 5, 15)
C_PANEL_BG = (10, 10, 20)  # Dark panel background
C_CYAN = (0, 255, 255)  # Cyan borders and accents
C_MAGENTA = (255, 0, 255)  # Magenta for title
C_TEXT = (255, 255, 255)  # White text
C_RED = (255, 50, 50)  # Red for warnings
C_ROAD = (15, 15, 25)
C_GRID = (0, 200, 255)  # Cyan grid lines
C_LANE = (255, 100, 255)  # Magenta lane markers
C_PLAYER = (0, 255, 255)  # Cyan car
C_PLAYER_GLOW = (0, 200, 255)
C_ENEMY = (255, 50, 50)  # Red obstacles
C_ENEMY_GLOW = (255, 0, 0)
C_COIN = (255, 215, 0)  # Gold coins
C_COIN_GLOW = (255, 255, 100)
C_BOOST = (255, 200, 0)  # Orange boost
C_BRAKE = (150, 100, 255)  # Purple brake
C_BUILDING_WINDOW = [(0, 150, 255), (255, 100, 255), (255, 255, 100)]  # Blue, pink, yellow windows
# Sunset colors for synthwave background
C_SUNSET_ORANGE = (255, 100, 50)
C_SUNSET_PINK = (255, 50, 150)
C_SUNSET_PURPLE = (150, 50, 255)
C_PALM = (0, 150, 0)  # Palm tree green

# ==========================================
# PARTICLE SYSTEM
# ==========================================
class Particle:
    def __init__(self, x, y, color, velocity, lifetime=30):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(2, 5)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        self.vy += 0.2  # Gravity
    
    def draw(self, screen):
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        color = tuple(min(255, c) for c in self.color[:3])
        size = max(1, int(self.size * (self.lifetime / self.max_lifetime)))
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), size)

class ParticleSystem:
    def __init__(self):
        self.particles = []
    
    def add_particles(self, x, y, color, count=5):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            self.particles.append(Particle(
                x, y, color,
                (math.cos(angle) * speed, math.sin(angle) * speed),
                random.randint(20, 40)
            ))
    
    def update(self):
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
    
    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

# ==========================================
# COIN SYSTEM
# ==========================================
class Coin:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.rotation = 0
        self.collected = False
        self.size = 20
        self.pulse = 0
    
    def update(self, speed):
        self.y += speed
        self.rotation += 5
        self.pulse += 0.2
        if self.rotation >= 360:
            self.rotation = 0
    
    def draw(self, screen):
        if self.collected:
            return
        
        # Glow effect
        pulse_size = self.size + int(3 * math.sin(self.pulse))
        for i in range(3):
            glow_alpha = 100 - i * 30
            glow_surf = pygame.Surface((pulse_size * 2 + i*4, pulse_size * 2 + i*4), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*C_COIN_GLOW, glow_alpha), 
                             (pulse_size + i*2, pulse_size + i*2), pulse_size + i*2)
            screen.blit(glow_surf, (self.x - pulse_size - i*2, self.y - pulse_size - i*2))
        
        # Coin body (golden circle)
        pygame.draw.circle(screen, C_COIN, (int(self.x), int(self.y)), self.size)
        pygame.draw.circle(screen, C_COIN_GLOW, (int(self.x), int(self.y)), self.size, 2)
        
        # Inner design (rotating)
        center_x, center_y = int(self.x), int(self.y)
        for i in range(8):
            angle = math.radians(self.rotation + i * 45)
            start_x = center_x + int(math.cos(angle) * (self.size * 0.3))
            start_y = center_y + int(math.sin(angle) * (self.size * 0.3))
            end_x = center_x + int(math.cos(angle) * (self.size * 0.7))
            end_y = center_y + int(math.sin(angle) * (self.size * 0.7))
            pygame.draw.line(screen, (255, 200, 0), (start_x, start_y), (end_x, end_y), 2)
        
        # Center dot
        pygame.draw.circle(screen, (255, 255, 200), (center_x, center_y), 3)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)

# ==========================================
# HAND TRACKING LOGIC
# ==========================================
class HandController:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
        self.cap = cv2.VideoCapture(0)
        self.steering = 0
        self.camera_available = self.check_camera_access()
    
    def check_camera_access(self):
        """Check if camera is accessible"""
        if self.cap is None or not self.cap.isOpened():
            return False
        ret, frame = self.cap.read()
        if not ret or frame is None:
            return False
        return True

    def process_input(self):
        ret, frame = self.cap.read()
        if not ret: return None, 0, "NEUTRAL"
        
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        
        action = "NEUTRAL"
        h, w, _ = frame.shape

        if results.multi_hand_landmarks and len(results.multi_hand_landmarks) == 2:
            # Get wrist positions
            h1 = results.multi_hand_landmarks[0].landmark[self.mp_hands.HandLandmark.WRIST]
            h2 = results.multi_hand_landmarks[1].landmark[self.mp_hands.HandLandmark.WRIST]
            
            # Sort left/right hands
            if h1.x > h2.x: h1, h2 = h2, h1
            
            # Calculate Steering (Angle)
            dy = h2.y - h1.y
            dx = h2.x - h1.x
            angle = math.degrees(math.atan2(dy, dx))
            self.steering = np.clip(angle / 45.0, -1.0, 1.0) # -1 is Left, 1 is Right

            # Calculate Action (Height)
            avg_y = (h1.y + h2.y) / 2
            if avg_y < 0.3: action = "BOOST"  # Hands High
            elif avg_y > 0.7: action = "BRAKE" # Hands Low

            # Draw visual line on camera
            cv2.line(frame, (int(h1.x*w), int(h1.y*h)), (int(h2.x*w), int(h2.y*h)), (0,255,0), 3)

        return frame, self.steering, action

# ==========================================
# GAME ENGINE
# ==========================================
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Neon Overdrive: Supabase Edition")
        self.clock = pygame.time.Clock()
        
        # Enhanced fonts
        try:
            self.title_font = pygame.font.Font(None, 72)
            self.big_font = pygame.font.Font(None, 48)
            self.font = pygame.font.Font(None, 32)
            self.small_font = pygame.font.Font(None, 24)
        except:
            self.title_font = pygame.font.SysFont("Arial", 72, bold=True)
            self.big_font = pygame.font.SysFont("Arial", 48, bold=True)
            self.font = pygame.font.SysFont("Arial", 32)
            self.small_font = pygame.font.SysFont("Arial", 24)
        
        self.controller = HandController()
        self.particle_system = ParticleSystem()
        self.state = "MENU" # MENU, PLAY, OVER
        self.reset()
        self.leaderboard = []
        self.road_offset = 0
        self.menu_glow = 0
        # Initialize building data for consistent cityscape
        self.building_data = None
        self.beam_data = None

    def reset(self):
        self.score = 0
        self.coins_collected = 0
        self.speed = 10
        self.car_x = WINDOW_WIDTH // 2
        self.obstacles = [] # List of blocks
        self.coins = [] # List of coins
        self.frame_count = 0
        self.road_offset = 0
        self.particle_system.particles = []

    def fetch_leaderboard(self):
        if supabase:
            try:
                # Get top 5 scores
                data = supabase.table("leaderboard").select("*").order("score", desc=True).limit(5).execute()
                self.leaderboard = data.data
            except Exception as e: 
                print(f"Error fetching leaderboard: {e}")

    def save_score(self, name):
        if supabase:
            try:
                supabase.table("leaderboard").insert({"player_name": name, "score": int(self.score)}).execute()
                print("Score saved!")
            except Exception as e:
                print(f"Error saving score: {e}")
    
    def draw_glow_rect(self, screen, rect, color, glow_color, width=3):
        """Draw a rectangle with glow effect"""
        # Outer glow
        for i in range(3):
            glow_rect = pygame.Rect(rect.x - i, rect.y - i, rect.w + i*2, rect.h + i*2)
            alpha = 50 - i * 15
            glow_surf = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (*glow_color, alpha), (0, 0, glow_rect.w, glow_rect.h), width)
            screen.blit(glow_surf, (glow_rect.x, glow_rect.y))
        # Main rect
        pygame.draw.rect(screen, color, rect, width)
    
    def draw_car(self, screen, x, y, color, glow_color, width=60, height=100):
        """Draw a futuristic sports car (Countach style) with glow"""
        center_x = x + width // 2
        
        # Car body points (low, angular sports car shape)
        body_points = [
            (x + width*0.1, y + height),  # Bottom left
            (x + width*0.2, y + height*0.7),  # Lower left
            (x + width*0.15, y + height*0.3),  # Upper left (angled windshield)
            (x + width*0.4, y + height*0.1),  # Top left peak
            (x + width*0.6, y + height*0.1),  # Top right peak
            (x + width*0.85, y + height*0.3),  # Upper right
            (x + width*0.8, y + height*0.7),  # Lower right
            (x + width*0.9, y + height),  # Bottom right
        ]
        
        # Glow effect
        for i in range(8):
            glow_points = [(px + random.randint(-1, 1), py + random.randint(-1, 1)) for px, py in body_points]
            alpha = 40 - i * 4
            if alpha > 0:
                glow_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
                pygame.draw.polygon(glow_surf, (*glow_color, alpha), glow_points)
                screen.blit(glow_surf, (0, 0))
        
        # Main car body
        pygame.draw.polygon(screen, color, body_points)
        
        # Neon accent lines
        accent_points = [
            (x + width*0.2, y + height*0.7),
            (x + width*0.4, y + height*0.1),
            (x + width*0.6, y + height*0.1),
            (x + width*0.8, y + height*0.7),
        ]
        pygame.draw.lines(screen, glow_color, False, accent_points, 2)
        
        # Windshield (dark with reflection)
        windshield_points = [
            (x + width*0.15, y + height*0.3),
            (x + width*0.4, y + height*0.1),
            (x + width*0.6, y + height*0.1),
            (x + width*0.85, y + height*0.3),
        ]
        pygame.draw.polygon(screen, (0, 0, 30), windshield_points)
        # Reflection line
        pygame.draw.line(screen, (100, 150, 255), 
                        (x + width*0.3, y + height*0.2), 
                        (x + width*0.7, y + height*0.2), 2)
        
        # Side windows
        pygame.draw.polygon(screen, (0, 0, 20), [
            (x + width*0.2, y + height*0.7),
            (x + width*0.15, y + height*0.3),
            (x + width*0.4, y + height*0.1),
            (x + width*0.4, y + height*0.5),
        ])
        pygame.draw.polygon(screen, (0, 0, 20), [
            (x + width*0.6, y + height*0.1),
            (x + width*0.85, y + height*0.3),
            (x + width*0.8, y + height*0.7),
            (x + width*0.6, y + height*0.5),
        ])
        
        # Wheels (larger, more visible)
        wheel_y = y + height - 8
        wheel_size = 10
        # Left wheel
        pygame.draw.circle(screen, (20, 20, 20), (x + width*0.25, wheel_y), wheel_size)
        pygame.draw.circle(screen, (50, 50, 50), (x + width*0.25, wheel_y), wheel_size, 2)
        pygame.draw.circle(screen, (100, 100, 100), (x + width*0.25, wheel_y), 4)
        # Right wheel
        pygame.draw.circle(screen, (20, 20, 20), (x + width*0.75, wheel_y), wheel_size)
        pygame.draw.circle(screen, (50, 50, 50), (x + width*0.75, wheel_y), wheel_size, 2)
        pygame.draw.circle(screen, (100, 100, 100), (x + width*0.75, wheel_y), 4)
        
        # Neon underglow
        underglow_y = y + height
        for i in range(3):
            alpha = 80 - i * 25
            underglow_surf = pygame.Surface((width + i*4, 10), pygame.SRCALPHA)
            pygame.draw.ellipse(underglow_surf, (*glow_color, alpha), (0, 0, width + i*4, 10))
            screen.blit(underglow_surf, (x - i*2, underglow_y))
    
    def draw_obstacle(self, screen, x, y, color, glow_color, size=50):
        """Draw a stylized obstacle with glow"""
        # Glow effect
        for i in range(5):
            glow_rect = pygame.Rect(x - i, y - i, size + i*2, size + i*2)
            alpha = 40 - i * 7
            if alpha > 0:
                glow_surf = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
                pygame.draw.rect(glow_surf, (*glow_color, alpha), (0, 0, glow_rect.w, glow_rect.h))
                screen.blit(glow_surf, (glow_rect.x, glow_rect.y))
        # Main obstacle (diamond shape)
        center_x, center_y = x + size//2, y + size//2
        points = [
            (center_x, y),
            (x + size, center_y),
            (center_x, y + size),
            (x, center_y)
        ]
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, glow_color, points, 2)
    
    def draw_synthwave_background(self, screen, offset):
        """Draw synthwave background with sunset, grid road, and palm trees"""
        # Sky gradient (dark to sunset colors)
        sunset_start = 150
        for y in range(sunset_start):
            if y < sunset_start * 0.3:
                # Dark blue to purple
                r = int(5 + (y / (sunset_start * 0.3)) * 20)
                g = int(5 + (y / (sunset_start * 0.3)) * 10)
                b = int(15 + (y / (sunset_start * 0.3)) * 40)
            elif y < sunset_start * 0.6:
                # Purple to pink
                t = (y - sunset_start * 0.3) / (sunset_start * 0.3)
                r = int(25 + t * 200)
                g = int(15 + t * 35)
                b = int(55 + t * 95)
            else:
                # Pink to orange
                t = (y - sunset_start * 0.6) / (sunset_start * 0.4)
                r = int(225 + t * 30)
                g = int(50 + t * 50)
                b = int(150 - t * 100)
            pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))
        
        # Sunset disk (stylized sun)
        sun_center_y = sunset_start
        sun_radius = 80
        for i in range(5):
            alpha = 200 - i * 40
            sun_surf = pygame.Surface((WINDOW_WIDTH, sun_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(sun_surf, (*C_SUNSET_ORANGE, alpha), 
                             (WINDOW_WIDTH // 2, sun_radius), sun_radius - i * 5)
            screen.blit(sun_surf, (0, sun_center_y - sun_radius))
        
        # Sunset stripes
        stripe_y = sun_center_y - 20
        for i in range(8):
            stripe_height = 3
            stripe_y += stripe_height + 2
            if i % 2 == 0:
                pygame.draw.rect(screen, C_SUNSET_PINK, (0, stripe_y, WINDOW_WIDTH, stripe_height))
            else:
                pygame.draw.rect(screen, C_SUNSET_PURPLE, (0, stripe_y, WINDOW_WIDTH, stripe_height))
        
        # Palm trees (silhouettes on sides)
        tree_y = sun_center_y + 20
        for side in [0, 1]:
            tree_x = 50 if side == 0 else WINDOW_WIDTH - 50
            # Trunk
            pygame.draw.rect(screen, (20, 20, 20), (tree_x - 5, tree_y, 10, 80))
            # Fronds
            for i in range(6):
                angle = -60 + i * 20
                end_x = tree_x + int(math.cos(math.radians(angle)) * 30)
                end_y = tree_y + int(math.sin(math.radians(angle)) * 30)
                pygame.draw.line(screen, C_PALM, (tree_x, tree_y), (end_x, end_y), 3)
        
        # Smooth road (no grid) - Retrowave style
        road_y = sun_center_y + 100
        road_height = WINDOW_HEIGHT - road_y
        pygame.draw.rect(screen, C_ROAD, (0, road_y, WINDOW_WIDTH, road_height))
        
        # Perspective road lines for depth (Retrowave style)
        # Center line with perspective
        center_x = WINDOW_WIDTH // 2
        vanishing_y = road_y + 50  # Vanishing point
        for i in range(10):
            line_y = road_y + (i * 30) + (offset % 30)
            if line_y < WINDOW_HEIGHT:
                # Perspective width (narrower at top)
                width_factor = 1.0 - (line_y - road_y) / road_height * 0.3
                line_width = int(4 * width_factor)
                line_alpha = int(200 * (1.0 - (line_y - road_y) / road_height))
                if line_alpha > 0:
                    line_surf = pygame.Surface((line_width, 20), pygame.SRCALPHA)
                    pygame.draw.rect(line_surf, (*C_LANE, line_alpha), (0, 0, line_width, 20))
                    screen.blit(line_surf, (center_x - line_width//2, line_y))
        
        # Lane markers (glowing) - Retrowave style
        lane_width = WINDOW_WIDTH // 4
        marker_height = 40
        marker_spacing = 60
        
        for lane in range(1, 4):
            lane_x = lane * lane_width
            marker_y = (road_y + offset) % marker_spacing
            while marker_y < road_height:
                # Glow
                for i in range(3):
                    glow_alpha = 150 - i * 50
                    glow_surf = pygame.Surface((8 + i*2, marker_height), pygame.SRCALPHA)
                    pygame.draw.rect(glow_surf, (*C_LANE, glow_alpha), (0, 0, 8 + i*2, marker_height))
                    screen.blit(glow_surf, (lane_x - 4 - i, road_y + marker_y))
                # Main marker
                pygame.draw.rect(screen, C_LANE, 
                    (lane_x - 2, road_y + marker_y, 4, marker_height))
                marker_y += marker_spacing
        
        # Road edges (glowing)
        for i in range(3):
            edge_alpha = 200 - i * 60
            edge_surf = pygame.Surface((WINDOW_WIDTH, 5 + i*2), pygame.SRCALPHA)
            pygame.draw.rect(edge_surf, (*C_LANE, edge_alpha), (0, 0, WINDOW_WIDTH, 5 + i*2))
            screen.blit(edge_surf, (0, road_y - 2 - i))
            screen.blit(edge_surf, (0, WINDOW_HEIGHT - 3 - i))
    
    def draw_text_with_shadow(self, screen, text, font, color, pos, shadow_color=(0, 0, 0)):
        """Draw text with shadow for better visibility"""
        shadow = font.render(text, True, shadow_color)
        text_surf = font.render(text, True, color)
        screen.blit(shadow, (pos[0] + 2, pos[1] + 2))
        screen.blit(text_surf, pos)
    
    def draw_pixelated_text(self, screen, text, font, color, pos, pixel_size=2):
        """Draw text with pixelated/retro effect"""
        if isinstance(color, tuple) and len(color) == 4:
            # Remove alpha for rendering
            color = color[:3]
        text_surf = font.render(text, True, color)
        # Scale down and up for pixelation
        small = pygame.transform.scale(text_surf, (text_surf.get_width() // pixel_size, text_surf.get_height() // pixel_size))
        pixelated = pygame.transform.scale(small, (text_surf.get_width(), text_surf.get_height()))
        screen.blit(pixelated, pos)
    
    def draw_panel(self, screen, rect, border_color=C_CYAN, bg_alpha=200):
        """Draw a dark semi-transparent panel with glowing cyan border"""
        # Background
        panel_surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(panel_surf, (*C_PANEL_BG, bg_alpha), (0, 0, rect.w, rect.h))
        screen.blit(panel_surf, (rect.x, rect.y))
        
        # Glowing border
        for i in range(3):
            border_rect = pygame.Rect(rect.x - i, rect.y - i, rect.w + i*2, rect.h + i*2)
            alpha = 255 - i * 80
            border_surf = pygame.Surface((border_rect.w, border_rect.h), pygame.SRCALPHA)
            pygame.draw.rect(border_surf, (*border_color, alpha), (0, 0, border_rect.w, border_rect.h), 2)
            screen.blit(border_surf, (border_rect.x, border_rect.y))
    
    def draw_cityscape_background(self, screen):
        """Draw futuristic cityscape at night"""
        # Dark sky gradient
        for y in range(WINDOW_HEIGHT):
            intensity = int(5 + (y / WINDOW_HEIGHT) * 10)
            color = (intensity, intensity, intensity + 5)
            pygame.draw.line(screen, color, (0, y), (WINDOW_WIDTH, y))
        
        # Buildings (skyscrapers) - use consistent positions
        if self.building_data is None:
            # Initialize building data once
            self.building_data = []
            building_x_positions = [50, 150, 250, 750, 850, 950]
            for x in building_x_positions:
                self.building_data.append({
                    'x': x,
                    'height': random.randint(200, 400),
                    'width': random.randint(40, 80),
                    'windows': []
                })
                # Pre-generate window positions
                building = self.building_data[-1]
                building_y = WINDOW_HEIGHT - building['height']
                window_spacing = 15
                for wy in range(building_y + 20, WINDOW_HEIGHT - 20, window_spacing):
                    for wx in range(x + 10, x + building['width'] - 10, window_spacing):
                        if random.random() > 0.3:
                            building['windows'].append((wx, wy, random.choice(C_BUILDING_WINDOW)))
        
        # Draw buildings
        for building in self.building_data:
            building_y = WINDOW_HEIGHT - building['height']
            # Building silhouette
            pygame.draw.rect(screen, (15, 15, 25), 
                            (building['x'], building_y, building['width'], building['height']))
            # Windows
            for wx, wy, window_color in building['windows']:
                pygame.draw.rect(screen, window_color, (wx, wy, 8, 10))
        
        # Smooth ground (no grid) - Retrowave style
        
        # Cyan beams/lines in sky (static)
        if self.beam_data is None:
            self.beam_data = []
            for i in range(3):
                self.beam_data.append({
                    'y': 50 + i * 100,
                    'start_x': random.randint(0, WINDOW_WIDTH),
                    'end_x': random.randint(0, WINDOW_WIDTH)
                })
        
        for beam in self.beam_data:
            # Glow
            for j in range(3):
                beam_surf = pygame.Surface((WINDOW_WIDTH, 3 + j*2), pygame.SRCALPHA)
                pygame.draw.line(beam_surf, (*C_CYAN, 100 - j*30), 
                               (beam['start_x'], 1 + j), (beam['end_x'], 1 + j), 2)
                screen.blit(beam_surf, (0, beam['y'] - 1 - j))
    
    def draw_control_icon(self, screen, x, y, icon_type, size=40):
        """Draw control icons (steer, boost, brake)"""
        center_x, center_y = x + size//2, y + size//2
        arrow_size = size//3  # Define arrow_size for all icons
        
        if icon_type == "STEER":
            # Circular arrow
            pygame.draw.circle(screen, C_CYAN, (center_x, center_y), size//2, 2)
            # Arrow
            arrow_points = [
                (center_x, center_y - size//3),
                (center_x - size//4, center_y),
                (center_x, center_y + size//6),
                (center_x + size//4, center_y)
            ]
            pygame.draw.polygon(screen, C_CYAN, arrow_points)
        
        elif icon_type == "BOOST":
            # Two upward arrows spreading
            # Left arrow
            left_arrow = [
                (center_x - size//3, center_y + arrow_size),
                (center_x - size//3 - arrow_size//2, center_y),
                (center_x - size//3 + arrow_size//2, center_y)
            ]
            pygame.draw.polygon(screen, C_CYAN, left_arrow)
            # Right arrow
            right_arrow = [
                (center_x + size//3, center_y + arrow_size),
                (center_x + size//3 - arrow_size//2, center_y),
                (center_x + size//3 + arrow_size//2, center_y)
            ]
            pygame.draw.polygon(screen, C_CYAN, right_arrow)
        
        elif icon_type == "BRAKE":
            # Horizontal lines with downward arrow
            pygame.draw.line(screen, C_CYAN, (center_x - size//2, center_y - size//3), 
                           (center_x + size//2, center_y - size//3), 2)
            pygame.draw.line(screen, C_CYAN, (center_x - size//2, center_y), 
                           (center_x + size//2, center_y), 2)
            # Down arrow
            arrow = [
                (center_x, center_y + size//3),
                (center_x - arrow_size//2, center_y + size//6),
                (center_x + arrow_size//2, center_y + size//6)
            ]
            pygame.draw.polygon(screen, C_CYAN, arrow)

    def run(self):
        player_name = ""
        running = True
        
        while running:
            # Handle Events First (before state machine)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: 
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and self.state == "MENU":
                        self.fetch_leaderboard() # Refresh
                        self.state = "PLAY"
                        self.reset()
                    elif self.state == "OVER":
                        if event.key == pygame.K_RETURN:
                            self.save_score(player_name if player_name else "Guest")
                            self.state = "MENU"
                            player_name = ""
                        elif event.key == pygame.K_BACKSPACE:
                            player_name = player_name[:-1]
                        else:
                            player_name += event.unicode
            
            # 1. Input
            cam, steer, action = self.controller.process_input()
            self.frame_count += 1

            # 2. State Machine
            if self.state == "MENU":
                # Draw cityscape background
                self.draw_cityscape_background(self.screen)
                
                # HUD Panels (Top corners)
                # SCORE panel (top left)
                score_panel = pygame.Rect(20, 20, 180, 100)
                self.draw_panel(self.screen, score_panel, C_CYAN)
                self.draw_pixelated_text(self.screen, "SCORE", self.small_font, C_TEXT, (30, 30))
                score_str = f"{int(self.score):06d}"
                score_text = self.big_font.render(score_str, True, C_TEXT)
                self.screen.blit(score_text, (30, 50))
                
                # SPEED panel (top right)
                speed_panel = pygame.Rect(WINDOW_WIDTH - 200, 20, 180, 100)
                self.draw_panel(self.screen, speed_panel, C_CYAN)
                self.draw_pixelated_text(self.screen, "SPEED", self.small_font, C_TEXT, (WINDOW_WIDTH - 190, 30))
                speed_str = f"{int(self.speed)} KM/H"
                speed_text = self.font.render(speed_str, True, C_TEXT)
                self.screen.blit(speed_text, (WINDOW_WIDTH - 190, 50))
                # Speed bar
                bar_width = 160
                bar_height = 8
                bar_x = WINDOW_WIDTH - 190
                bar_y = 80
                pygame.draw.rect(self.screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height))
                filled_width = int((self.speed / 20) * bar_width)
                pygame.draw.rect(self.screen, C_CYAN, (bar_x, bar_y, filled_width, bar_height))
                
                # Central Panel
                center_panel = pygame.Rect(WINDOW_WIDTH//2 - 400, 150, 800, 450)
                self.draw_panel(self.screen, center_panel, C_CYAN, 220)
                
                # Title (Magenta, pixelated)
                title_text = "NEON OVERDRIVE"
                title_x = WINDOW_WIDTH//2 - self.title_font.size(title_text)[0]//2
                title_y = 180
                # Glow effect
                for i in range(5):
                    glow_alpha = 150 - i * 25
                    glow_surf = self.title_font.render(title_text, True, (*C_MAGENTA, glow_alpha))
                    self.screen.blit(glow_surf, (title_x + i, title_y + i))
                self.draw_pixelated_text(self.screen, title_text, self.title_font, C_MAGENTA, (title_x, title_y))
                
                # Subtitle
                subtitle_text = "GESTURE CONTROLLED RACING"
                subtitle_x = WINDOW_WIDTH//2 - self.font.size(subtitle_text)[0]//2
                self.draw_pixelated_text(self.screen, subtitle_text, self.font, C_TEXT, (subtitle_x, 250))
                
                # Control Instruction Boxes
                box_width = 220
                box_height = 140
                box_spacing = 30
                total_width = box_width * 3 + box_spacing * 2
                start_x = WINDOW_WIDTH//2 - total_width//2
                box_y = 300
                
                controls = [
                    ("STEER", "Hold hands like a wheel.\nRotate to turn."),
                    ("BOOST", "Push hands FORWARD\n(spread out) to accelerate."),
                    ("BRAKE", "Pull hands CLOSE\nto chest to brake.")
                ]
                
                for i, (control_name, control_desc) in enumerate(controls):
                    box_x = start_x + i * (box_width + box_spacing)
                    control_box = pygame.Rect(box_x, box_y, box_width, box_height)
                    self.draw_panel(self.screen, control_box, C_CYAN, 200)
                    
                    # Icon
                    icon_x = box_x + box_width//2 - 20
                    icon_y = box_y + 20
                    self.draw_control_icon(self.screen, icon_x, icon_y, control_name, 40)
                    
                    # Control name
                    name_x = box_x + box_width//2 - self.small_font.size(control_name)[0]//2
                    self.draw_pixelated_text(self.screen, control_name, self.small_font, C_CYAN, (name_x, box_y + 70))
                    
                    # Description
                    desc_lines = control_desc.split('\n')
                    for j, line in enumerate(desc_lines):
                        line_x = box_x + box_width//2 - self.small_font.size(line)[0]//2
                        self.draw_pixelated_text(self.screen, line, self.small_font, C_TEXT, 
                                               (line_x, box_y + 95 + j * 18))
                
                # Camera Status
                cam_y = box_y + box_height + 30
                # Check camera access
                camera_available = self.controller.check_camera_access()
                
                if camera_available:
                    cam_status_text = "CAMERA ACCESS GRANTED"
                    cam_status_color = C_CYAN
                    cam_desc = "WEBCAM ACTIVE · PROCESSING LOCAL · NO DATA SENT"
                else:
                    cam_status_text = "CAMERA ACCESS DENIED"
                    cam_status_color = C_RED
                    cam_desc = "REQUIRES WEBCAM · PROCESSING LOCAL · NO DATA SENT"
                
                cam_status_x = WINDOW_WIDTH//2 - self.font.size(cam_status_text)[0]//2
                cam_status = self.font.render(cam_status_text, True, cam_status_color)
                self.screen.blit(cam_status, (cam_status_x, cam_y))
                
                cam_desc_x = WINDOW_WIDTH//2 - self.small_font.size(cam_desc)[0]//2
                self.draw_pixelated_text(self.screen, cam_desc, self.small_font, C_TEXT, (cam_desc_x, cam_y + 35))
                
                # Start instruction
                start_y = cam_y + 70
                start_text = "Press SPACE to Start"
                start_x = WINDOW_WIDTH//2 - self.font.size(start_text)[0]//2
                pulse = int(200 + 55 * math.sin(self.frame_count * 0.1))
                start_color = (pulse, pulse, pulse)
                self.draw_pixelated_text(self.screen, start_text, self.font, start_color, (start_x, start_y))

            elif self.state == "PLAY":
                # Draw synthwave background
                self.draw_synthwave_background(self.screen, self.road_offset)
                
                # Update road scrolling
                self.road_offset += self.speed
                if self.road_offset > 60:
                    self.road_offset = 0
                
                # Movement
                if steer < -0.2: self.car_x -= 10 # Move Left
                if steer > 0.2: self.car_x += 10  # Move Right
                self.car_x = max(100, min(WINDOW_WIDTH-100, self.car_x)) # Keep in bounds

                # Speed Logic
                if action == "BOOST": 
                    self.speed = 20
                    # Boost particles
                    if self.frame_count % 3 == 0:
                        self.particle_system.add_particles(
                            self.car_x + 30, WINDOW_HEIGHT - 20,
                            C_BOOST, 3
                        )
                elif action == "BRAKE": 
                    self.speed = 5
                    # Brake particles
                    if self.frame_count % 5 == 0:
                        self.particle_system.add_particles(
                            self.car_x + 30, WINDOW_HEIGHT - 20,
                            C_BRAKE, 2
                        )
                else: 
                    self.speed = 10
                
                self.score += self.speed / 10

                # Spawn obstacles
                if random.randint(0, 50) == 0:
                    ox = random.randint(100, WINDOW_WIDTH-100)
                    self.obstacles.append([ox, -50]) # Spawn at top
                
                # Spawn coins
                if random.randint(0, 30) == 0:
                    coin_x = random.randint(100, WINDOW_WIDTH-100)
                    self.coins.append(Coin(coin_x, -30))

                player_y = WINDOW_HEIGHT - 120
                player_rect = pygame.Rect(self.car_x, player_y, 60, 100)
                
                # Update and draw obstacles
                for obs in self.obstacles[:]:
                    obs[1] += self.speed # Move down
                    obs_rect = pygame.Rect(obs[0], obs[1], 50, 50)
                    
                    # Draw Obstacle with glow
                    self.draw_obstacle(self.screen, obs[0], obs[1], C_ENEMY, C_ENEMY_GLOW, 50)
                    
                    # Remove if off screen
                    if obs[1] > WINDOW_HEIGHT:
                        self.obstacles.remove(obs)
                        continue
                    
                    # Collision
                    if player_rect.colliderect(obs_rect):
                        # Explosion particles
                        for _ in range(20):
                            self.particle_system.add_particles(
                                obs[0] + 25, obs[1] + 25,
                                C_ENEMY, 1
                            )
                        self.state = "OVER"
                        self.fetch_leaderboard()
                
                # Update and draw coins
                for coin in self.coins[:]:
                    coin.update(self.speed)
                    
                    # Remove if off screen or collected
                    if coin.y > WINDOW_HEIGHT:
                        self.coins.remove(coin)
                        continue
                    
                    if coin.collected:
                        self.coins.remove(coin)
                        continue
                    
                    # Check collision with player
                    if player_rect.colliderect(coin.get_rect()):
                        coin.collected = True
                        self.coins_collected += 1
                        self.score += 50  # Bonus points for coins
                        # Collection particles
                        for _ in range(15):
                            self.particle_system.add_particles(
                                coin.x, coin.y,
                                C_COIN, 1
                            )
                    
                    # Draw coin
                    coin.draw(self.screen)

                # Draw Player car with glow
                self.draw_car(self.screen, self.car_x, player_y, C_PLAYER, C_PLAYER_GLOW)
                
                # Update and draw particles
                self.particle_system.update()
                self.particle_system.draw(self.screen)
                
                # Speed lines effect
                if self.speed > 15:
                    for i in range(8):
                        line_x = random.randint(0, WINDOW_WIDTH)
                        line_y = random.randint(200, WINDOW_HEIGHT)
                        line_length = random.randint(30, 60)
                        alpha = random.randint(80, 180)
                        line_surf = pygame.Surface((line_length, 2), pygame.SRCALPHA)
                        pygame.draw.line(line_surf, (255, 255, 255, alpha), (0, 0), (line_length, 0), 2)
                        self.screen.blit(line_surf, (line_x, line_y))
                
                # HUD Panels (matching menu style)
                # SCORE panel (top left)
                score_panel = pygame.Rect(20, 20, 180, 100)
                self.draw_panel(self.screen, score_panel, C_CYAN)
                self.draw_pixelated_text(self.screen, "SCORE", self.small_font, C_TEXT, (30, 30))
                score_str = f"{int(self.score):06d}"
                score_text = self.big_font.render(score_str, True, C_TEXT)
                self.screen.blit(score_text, (30, 50))
                
                # SPEED panel (top right)
                speed_panel = pygame.Rect(WINDOW_WIDTH - 200, 20, 180, 100)
                self.draw_panel(self.screen, speed_panel, C_CYAN)
                self.draw_pixelated_text(self.screen, "SPEED", self.small_font, C_TEXT, (WINDOW_WIDTH - 190, 30))
                speed_str = f"{int(self.speed)} KM/H"
                speed_text = self.font.render(speed_str, True, C_TEXT)
                self.screen.blit(speed_text, (WINDOW_WIDTH - 190, 50))
                # Speed bar
                bar_width = 160
                bar_height = 8
                bar_x = WINDOW_WIDTH - 190
                bar_y = 80
                pygame.draw.rect(self.screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height))
                filled_width = int((self.speed / 20) * bar_width)
                pygame.draw.rect(self.screen, C_CYAN, (bar_x, bar_y, filled_width, bar_height))
                
                # COINS panel (below score)
                coins_panel = pygame.Rect(20, 130, 180, 60)
                self.draw_panel(self.screen, coins_panel, C_COIN)
                self.draw_pixelated_text(self.screen, "COINS", self.small_font, C_TEXT, (30, 140))
                coins_str = f"{self.coins_collected}"
                coins_text = self.font.render(coins_str, True, C_COIN)
                self.screen.blit(coins_text, (30, 160))
                
                # Draw Webcam with synthwave border
                if cam is not None:
                    cam_surf = pygame.surfarray.make_surface(cv2.transpose(cv2.resize(cam, (160, 120))))
                    cam_bg = pygame.Surface((170, 130), pygame.SRCALPHA)
                    pygame.draw.rect(cam_bg, (0, 0, 0, 200), (0, 0, 170, 130))
                    pygame.draw.rect(cam_bg, (*C_LANE, 200), (0, 0, 170, 130), 2)
                    self.screen.blit(cam_bg, (WINDOW_WIDTH-180, 15))
                    self.screen.blit(cam_surf, (WINDOW_WIDTH-175, 20))

            elif self.state == "OVER":
                # Draw synthwave background for game over (static)
                self.draw_synthwave_background(self.screen, 0)
                
                # Animated game over text
                pulse = int(200 + 55 * math.sin(self.frame_count * 0.1))
                game_over_color = (255, pulse, pulse)
                
                self.draw_text_with_shadow(self.screen, "GAME OVER", self.big_font, game_over_color,
                    (WINDOW_WIDTH//2 - self.big_font.size("GAME OVER")[0]//2, 180))
                
                self.draw_text_with_shadow(self.screen, f"Final Score: {int(self.score)}", self.font, C_TEXT,
                    (WINDOW_WIDTH//2 - self.font.size(f"Final Score: {int(self.score)}")[0]//2, 250))
                
                self.draw_text_with_shadow(self.screen, f"Coins Collected: {self.coins_collected}", self.small_font, C_COIN,
                    (WINDOW_WIDTH//2 - self.small_font.size(f"Coins Collected: {self.coins_collected}")[0]//2, 290))
                
                # Name input with background
                input_bg = pygame.Surface((400, 60), pygame.SRCALPHA)
                pygame.draw.rect(input_bg, (0, 0, 0, 180), (0, 0, 400, 60))
                pygame.draw.rect(input_bg, C_PLAYER, (0, 0, 400, 60), 2)
                self.screen.blit(input_bg, (WINDOW_WIDTH//2 - 200, 350))
                
                self.draw_text_with_shadow(self.screen, "Type Name & Press Enter:", self.small_font, C_PLAYER,
                    (WINDOW_WIDTH//2 - 150, 320))
                
                name_disp = self.font.render(player_name + ("_" if self.frame_count % 30 < 15 else ""), True, C_TEXT)
                self.screen.blit(name_disp, (WINDOW_WIDTH//2 - self.font.size(player_name)[0]//2, 365))

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()

if __name__ == "__main__":
    Game().run()