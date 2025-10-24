import pygame, random, sys, os

# --- Initialize Pygame ---
pygame.init()
pygame.mixer.quit()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# --- Window setup ---
WIDTH, HEIGHT = 600, 600
CELL = 20
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("🐍 Retro Snake Arcade 🕹️")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)

# --- Colors ---
BLACK = (10, 10, 10)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 200, 0)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
RED = (255, 60, 60)
MAGENTA = (255, 0, 255)
ORANGE = (255, 165, 0)
WHITE = (255, 255, 255)
RAINBOW_COLORS = [(255,0,0),(255,127,0),(255,255,0),(0,255,0),(0,0,255),(75,0,130),(148,0,211)]

# --- High score ---
HIGH_SCORE_FILE = "highscore.txt"
def load_high_score():
    if os.path.exists(HIGH_SCORE_FILE):
        with open(HIGH_SCORE_FILE, "r") as f:
            try: return int(f.read())
            except: return 0
    return 0
def save_high_score(score):
    with open(HIGH_SCORE_FILE, "w") as f: f.write(str(score))
high_score = load_high_score()

# --- Sounds ---
def load_sound(filename):
    path = os.path.join(os.path.dirname(__file__), "sounds", filename)
    if not os.path.exists(path):
        print(f"[!] Missing sound: {path}")
        return None
    try: return pygame.mixer.Sound(path)
    except Exception as e:
        print(f"[!] Could not load {filename}: {e}")
        return None

snd_start = load_sound("Start.wav")
snd_eat   = load_sound("Eat.wav")
snd_crash = load_sound("Crash.wav")
snd_beep  = load_sound("Beep.wav")  # beep for pause

# --- Background music ---
music_path = os.path.join(os.path.dirname(__file__), "sounds", "bg_music.wav")
if os.path.exists(music_path):
    try:
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(0.3)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print("[!] Could not play music:", e)

# --- Game state ---
snake = [(300, 300)]
direction = (0, 0)
score = 0
running = False
paused = False
base_speed = 10
speed = base_speed
double_points = False
reverse_controls = False
ability_timer = 0
ABILITY_DURATION = 300
sprint_timer = 0
SPRINT_DURATION = 100

# --- Obstacles ---
obstacles = [
    {"pos": (200,200), "dir":1},
    {"pos": (400,400), "dir":-1},
    {"pos": (100,500), "dir":1}
]

# --- Fruit types ---
fruit_types = [
    {"name":"apple","color":RED,"points":10,"special":False},
    {"name":"banana","color":YELLOW,"points":20,"special":False},
    {"name":"cherry","color":MAGENTA,"points":30,"special":False},
    {"name":"star","color":CYAN,"points":0,"special":True},
    {"name":"rainbow","color":ORANGE,"points":0,"special":True,"effect":"random"},
]

def spawn_fruit():
    while True:
        x = random.randrange(0, WIDTH, CELL)
        y = random.randrange(0, HEIGHT, CELL)
        if (x, y) not in snake and all(x!=obs["pos"][0] or y!=obs["pos"][1] for obs in obstacles):
            fruit = {"pos":(x,y), "type":random.choice(fruit_types), "spawn_time":pygame.time.get_ticks()}
            return fruit

food = spawn_fruit()

# --- Draw functions ---
def draw_snake():
    flash = sprint_timer>0 and pygame.time.get_ticks()%200<100
    for i,pos in enumerate(snake):
        if i==0:
            color = GREEN
            if flash: color = YELLOW
        else:
            color = RAINBOW_COLORS[i % len(RAINBOW_COLORS)]
        pygame.draw.rect(screen,color,(*pos,CELL-2,CELL-2))

def draw_food():
    x,y = food["pos"]
    color = food["type"]["color"]
    if food["type"]["special"] and pygame.time.get_ticks()%500<250:
        color = WHITE
    pygame.draw.rect(screen,color,(*food["pos"],CELL,CELL))

def draw_obstacles():
    for obs in obstacles:
        pygame.draw.rect(screen, WHITE, (*obs["pos"],CELL,CELL))

def draw_scanlines():
    for y in range(0, HEIGHT, 4):
        pygame.draw.line(screen,(0,0,0,30),(0,y),(WIDTH,y))

# --- Game Over ---
def game_over_screen():
    global snake, direction
    if snd_crash: snd_crash.play()
    flash_colors = [RED,YELLOW,CYAN]
    flash_index = 0
    flash_timer = 0
    flash_delay = 500
    running_game_over = True
    while running_game_over:
        screen.fill(BLACK)
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                running_game_over = False
        flash_timer += clock.get_time()
        if flash_timer >= flash_delay:
            flash_timer = 0
            flash_index = (flash_index+1)%len(flash_colors)
        title = font.render("GAME OVER!", True, flash_colors[flash_index])
        screen.blit(title,(WIDTH//2-100,HEIGHT//2-50))
        score_text = font.render(f"Your Score: {score}", True, YELLOW)
        screen.blit(score_text,(WIDTH//2-90,HEIGHT//2))
        msg = font.render("Press SPACE to Restart", True, CYAN)
        screen.blit(msg,(WIDTH//2-140,HEIGHT//2+50))
        pygame.display.flip()
        clock.tick(30)

# --- Ability selection ---
def show_ability_selection():
    global double_points, speed, reverse_controls, ability_timer, sprint_timer
    selecting = True
    ability_chosen_text = ""
    while selecting:
        screen.fill(BLACK)
        title = font.render("Choose Your Ability!",True,CYAN)
        screen.blit(title,(WIDTH//2-140,HEIGHT//2-100))
        options = [
            "1 - Double Points (+10 per fruit)",
            "2 - Slow Down (-2 speed temporarily)",
            "3 - Sprint (+5 speed briefly, blinking!)",
            "4 - Reverse Controls (challenge)",
        ]
        for i,opt in enumerate(options):
            text = font.render(opt,True,YELLOW)
            screen.blit(text,(50,HEIGHT//2-30+i*40))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_1: double_points=True; ability_timer=ABILITY_DURATION; ability_chosen_text="Double Points!"; selecting=False
                elif e.key == pygame.K_2: speed=max(5,speed-2); ability_timer=ABILITY_DURATION; ability_chosen_text="Slowed Down!"; selecting=False
                elif e.key == pygame.K_3: speed+=5; sprint_timer=100; ability_chosen_text="Sprinting!"; selecting=False
                elif e.key == pygame.K_4: reverse_controls=True; ability_timer=ABILITY_DURATION; direction=(1,0); ability_chosen_text="Reverse Controls!"; selecting=False
    return ability_chosen_text

# --- Move snake ---
def move_snake():
    global running, score, food, high_score, speed, double_points, reverse_controls, ability_timer, sprint_timer
    dx, dy = direction
    if reverse_controls:
        dx, dy = -dx, -dy
    new_head = (snake[0][0]+dx*CELL, snake[0][1]+dy*CELL)
    if (new_head[0]<0 or new_head[0]>=WIDTH or new_head[1]<0 or new_head[1]>=HEIGHT or
        new_head in snake or any(new_head==obs["pos"] for obs in obstacles)):
        running=False
        game_over_screen()
        return ""
    snake.insert(0,new_head)

    ability_text = ""
    if new_head == food["pos"]:
        points = food["type"]["points"]
        if double_points: points*=2
        score+=points
        if score > high_score:
            high_score = score
            save_high_score(high_score)
        if snd_eat: snd_eat.play()
        food.update(spawn_fruit())
        if food["type"]["special"]:
            ability_text = show_ability_selection()
    else:
        snake.pop()
    return ability_text

# --- Main loop ---
ability_text_on_screen = ""
while True:
    screen.fill(BLACK)
    for e in pygame.event.get():
        if e.type == pygame.QUIT: pygame.quit(); sys.exit()
        if e.type == pygame.KEYDOWN:
            # Start / Restart
            if not running and e.key == pygame.K_SPACE:
                snake=[(300,300)]
                direction=(0,0)
                score=0
                running=True
                paused=False
                speed=base_speed
                double_points=False
                reverse_controls=False
                ability_timer=0
                sprint_timer=0
                ability_text_on_screen=""
                if snd_start: snd_start.play()
                pygame.display.flip()
                pygame.time.delay(1500)
                direction=(1,0)

            # Pause toggle
            if running and e.key == pygame.K_p:
                paused = not paused
                if paused:
                    pygame.mixer.music.pause()
                    if snd_beep: snd_beep.play()
                else:
                    pygame.mixer.music.unpause()

            # Movement
            if running and not paused:
                if e.key == pygame.K_UP and direction!=(0,1): direction=(0,-1)
                elif e.key == pygame.K_DOWN and direction!=(0,-1): direction=(0,1)
                elif e.key == pygame.K_LEFT and direction!=(1,0): direction=(-1,0)
                elif e.key == pygame.K_RIGHT and direction!=(-1,0): direction=(1,0)

    # Update obstacles
    for obs in obstacles:
        obs["pos"] = (obs["pos"][0]+obs["dir"]*CELL//5, obs["pos"][1])
        if obs["pos"][0] <= 0 or obs["pos"][0] >= WIDTH-CELL: obs["dir"]*=-1

    # Fruit respawn timer
    if pygame.time.get_ticks() - food["spawn_time"] > 5000:
        food.update(spawn_fruit())

    # Game update
    if running and not paused:
        ability_text = move_snake()
        if ability_text: ability_text_on_screen = ability_text

        if ability_timer>0:
            ability_timer -= 1
        else:
            double_points = False
            reverse_controls = False

        if sprint_timer>0:
            sprint_timer -= 1
        else:
            speed = base_speed + score//50

        draw_snake()
        draw_food()
        draw_obstacles()
        draw_scanlines()
        speed = speed if sprint_timer>0 else base_speed + score//50

        score_text=font.render(f"Score: {score}  High Score: {high_score}", True, YELLOW)
        screen.blit(score_text,(10,10))

        if ability_text_on_screen:
            text = font.render(ability_text_on_screen, True, CYAN)
            screen.blit(text,(WIDTH//2-100,50))

        pygame.mixer.music.set_volume(0.3 + min(score/500,0.2))

    elif paused:
        pause_text = font.render("PAUSED - Press P to Resume", True, CYAN)
        screen.blit(pause_text, (WIDTH//2 - 180, HEIGHT//2))
    elif not running:
        title=font.render("RETRO SNAKE 🐍", True, CYAN)
        screen.blit(title,(WIDTH//2-100,HEIGHT//2-50))
        msg=font.render("Press SPACE to Start", True, RED)
        screen.blit(msg,(WIDTH//2-120,HEIGHT//2))
        info=font.render("Use Arrow Keys to Move", True, YELLOW)
        screen.blit(info,(WIDTH//2-150,HEIGHT//2+40))

    pygame.display.flip()
    clock.tick(speed)
