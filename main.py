import pygame
import sys
import random
from PIL import Image

# 游戏常量
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 0.5

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (100, 100, 100)

# 方块类型
BLOCK_TYPES = {
    'yellow': {'color': YELLOW, 'effect': 'slowdown'},
    'red': {'color': RED, 'effect': 'explode'},
    'blue': {'color': BLUE, 'effect': 'speedup'}
}

class Particle:
    """粒子类，用于实现各种特效"""
    def __init__(self, x, y, color, velocity, life=1.0, size=4):
        self.x = x
        self.y = y
        self.color = color
        self.velocity = velocity
        self.life = life
        self.max_life = life
        self.size = size
    
    def update(self):
        """更新粒子状态"""
        self.x += self.velocity[0]
        self.y += self.velocity[1]
        self.life -= 0.02
        # 应用重力
        self.velocity[1] += GRAVITY * 0.2
    
    def draw(self, screen, camera_x, camera_y):
        """绘制粒子"""
        if self.life > 0:
            # 根据生命值调整透明度
            alpha = int(self.life / self.max_life * 255)
            particle_surface = pygame.Surface((self.size, self.size))
            particle_surface.fill(self.color)
            particle_surface.set_alpha(alpha)
            # 应用相机偏移
            draw_x = self.x - camera_x
            draw_y = self.y - camera_y
            screen.blit(particle_surface, (draw_x, draw_y))

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("闯关游戏")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # 游戏状态
        self.game_over = False
        self.level_complete = False
        
        # 相机系统
        self.camera_x = 0
        self.camera_y = 0
        
        # 初始化游戏元素
        self.player = Player(self)
        self.blocks = []
        self.available_blocks = []
        self.door = Door(self)
        self.particles = []  # 粒子列表
        
        # 从图片提取颜色比例
        self.color_ratios = self.extract_color_ratios("image1.jpg")
        self.generate_blocks()
        
        # 初始化云朵装饰
        self.clouds = self.create_clouds()
        self.cloud_speed = 0.5
        
    def extract_color_ratios(self, image_path):
        """从图片中提取颜色比例"""
        try:
            img = Image.open(image_path)
            img = img.resize((100, 100))  # 调整图片大小以提高处理速度
            pixels = list(img.getdata())
            
            # 简化颜色，只保留主要颜色
            color_counts = {
                'yellow': 0,
                'red': 0,
                'blue': 0
            }
            
            for pixel in pixels:
                r, g, b = pixel[:3]  # 忽略alpha通道
                
                # 调整颜色检测条件，使其更宽松
                # 计算各颜色通道的比例
                total_rgb = r + g + b
                if total_rgb == 0:
                    continue
                
                r_ratio = r / total_rgb
                g_ratio = g / total_rgb
                b_ratio = b / total_rgb
                
                # 判断颜色类型（更宽松的条件）
                if r_ratio > 0.4 and g_ratio > 0.4 and b_ratio < 0.3:
                    color_counts['yellow'] += 1
                elif r_ratio > 0.4 and g_ratio < 0.3 and b_ratio < 0.3:
                    color_counts['red'] += 1
                elif r_ratio < 0.3 and g_ratio < 0.3 and b_ratio > 0.4:
                    color_counts['blue'] += 1
            
            # 计算总像素数
            total = sum(color_counts.values())
            if total == 0:
                # 如果没有检测到颜色，使用默认比例
                return {'yellow': 0.33, 'red': 0.33, 'blue': 0.34}
            
            # 计算比例
            ratios = {}
            for color, count in color_counts.items():
                ratios[color] = count / total
            
            return ratios
        except Exception as e:
            print(f"提取颜色比例失败: {e}")
            # 使用默认比例
            return {'yellow': 0.33, 'red': 0.33, 'blue': 0.34}
    
    def generate_blocks(self):
        """根据颜色比例生成方块"""
        self.available_blocks = []
        total_blocks = 5
        
        # 根据比例分配方块数量
        yellow_count = int(total_blocks * self.color_ratios['yellow'])
        red_count = int(total_blocks * self.color_ratios['red'])
        blue_count = total_blocks - yellow_count - red_count
        
        # 确保至少有两种颜色的方块
        if yellow_count == 0 and blue_count == 0:
            # 如果只有红色，随机将一个红色方块替换为其他颜色
            if red_count > 1:
                red_count -= 1
                # 随机选择黄色或蓝色
                if random.random() > 0.5:
                    yellow_count += 1
                else:
                    blue_count += 1
        
        # 生成方块
        for _ in range(yellow_count):
            self.available_blocks.append('yellow')
        for _ in range(red_count):
            self.available_blocks.append('red')
        for _ in range(blue_count):
            self.available_blocks.append('blue')
        
        # 打乱方块顺序
        random.shuffle(self.available_blocks)
    
    def run(self):
        """游戏主循环"""
        while self.running:
            self.clock.tick(FPS)
            self.events()
            self.update()
            self.draw()
        
        pygame.quit()
        sys.exit()
    
    def events(self):
        """处理游戏事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            # 玩家输入
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    self.player.jump()
                # R键重新开始游戏（无论游戏状态如何）
                if event.key == pygame.K_r:
                    self.restart()
            
            # 鼠标点击放置方块
            if event.type == pygame.MOUSEBUTTONDOWN and not self.game_over and not self.level_complete:
                if self.available_blocks:
                    block_type = self.available_blocks.pop(0)
                    # 获取鼠标屏幕坐标
                    screen_x, screen_y = pygame.mouse.get_pos()
                    # 将屏幕坐标转换为游戏世界坐标（加上相机偏移）
                    world_x = screen_x + self.camera_x
                    world_y = screen_y + self.camera_y
                    # 对齐到网格
                    world_x = (world_x // 50) * 50
                    world_y = (world_y // 50) * 50
                    self.blocks.append(Block(self, world_x, world_y, block_type))
    
    def update(self):
        """更新游戏状态"""
        if not self.game_over and not self.level_complete:
            self.player.update()
            
            # 更新方块
            for block in self.blocks[:]:
                block.update()
                if block.exploded:
                    self.blocks.remove(block)
            
            # 更新粒子
            for particle in self.particles[:]:
                particle.update()
                if particle.life <= 0:
                    self.particles.remove(particle)
            
            # 更新云朵位置（缓慢移动）
            for cloud in self.clouds:
                cloud['x'] -= self.cloud_speed
                # 如果云朵移出屏幕左侧，重置到右侧
                if cloud['x'] + cloud['width'] < 0:
                    cloud['x'] = SCREEN_WIDTH + random.randint(50, 200)
            
            # 相机跟随玩家
            self.camera_x = self.player.rect.x - SCREEN_WIDTH // 2
            self.camera_y = self.player.rect.y - SCREEN_HEIGHT // 2
            
            # 检测胜利条件
            if self.door.check_collision(self.player):
                self.level_complete = True
            
            # 检测失败条件
            if self.player.rect.y > SCREEN_HEIGHT:
                self.game_over = True
    
    def draw(self):
        """绘制游戏画面"""
        # 创建渐变背景（从顶部浅蓝色到底部深蓝色）
        gradient_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            # 计算渐变颜色
            r = 173 + int((255 - 173) * (y / SCREEN_HEIGHT))
            g = 216 + int((255 - 216) * (y / SCREEN_HEIGHT))
            b = 230 + int((255 - 230) * (y / SCREEN_HEIGHT))
            pygame.draw.line(gradient_surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        self.screen.blit(gradient_surface, (0, 0))
        
        # 应用相机偏移绘制游戏元素
        # 绘制高台（下面是虚空）
        # 左侧高台（较低）
        self.draw_platform(100 - self.camera_x, 450 - self.camera_y, 150, 150)
        # 右侧高台（较高，距离更远）
        self.draw_platform(800 - self.camera_x, 350 - self.camera_y, 150, 250)
        
        # 绘制云朵装饰
        self.draw_clouds()
        
        # 绘制门
        self.door.draw(self.camera_x, self.camera_y)
        
        # 绘制方块
        for block in self.blocks:
            block.draw(self.camera_x, self.camera_y)
        
        # 绘制玩家
        self.player.draw(self.camera_x, self.camera_y)
        
        # 绘制粒子
        for particle in self.particles:
            particle.draw(self.screen, self.camera_x, self.camera_y)
        
        # 绘制可用方块（不受相机影响）
        self.draw_available_blocks()
        
        # 绘制游戏状态（不受相机影响）
        if self.game_over:
            self.draw_game_over()
        if self.level_complete:
            self.draw_level_complete()
        
        pygame.display.flip()
    
    def add_particles(self, x, y, count, color, speed_range=5):
        """添加粒子效果"""
        for _ in range(count):
            # 随机速度和方向
            vx = random.uniform(-speed_range, speed_range)
            vy = random.uniform(-speed_range, speed_range)
            velocity = [vx, vy]
            # 随机大小
            size = random.randint(2, 6)
            # 创建粒子
            particle = Particle(x, y, color, velocity, size=size)
            self.particles.append(particle)
    
    def draw_available_blocks(self):
        """绘制可用方块"""
        for i, block_type in enumerate(self.available_blocks):
            # 创建临时方块对象来获取其带有渐变效果的图像
            temp_block = Block(self, 0, 0, block_type)
            # 绘制方块阴影
            shadow_offset = 3
            pygame.draw.rect(self.screen, (50, 50, 50, 100), 
                           (10 + i * 60 + shadow_offset, 10 + shadow_offset, 50, 50), 
                           border_radius=3)
            # 绘制方块
            self.screen.blit(temp_block.image, (10 + i * 60, 10))
            # 绘制方块类型标识
            try:
                font = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 20)
            except:
                font = pygame.font.SysFont("Arial", 20)
            
            # 获取方块类型对应的字符
            if block_type == 'yellow':
                char = 'S'
            elif block_type == 'red':
                char = 'B'
            elif block_type == 'blue':
                char = 'F'
            
            # 绘制文字阴影
            text_shadow = font.render(char, True, (0, 0, 0, 100))
            self.screen.blit(text_shadow, (10 + i * 60 + 21, 10 + 16))
            # 绘制文字
            text = font.render(char, True, (255, 255, 255))
            self.screen.blit(text, (10 + i * 60 + 20, 10 + 15))
    
    def draw_game_over(self):
        """绘制游戏结束画面"""
        try:
            font = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 74)
        except:
            font = pygame.font.SysFont("SimHei", 74)
        text = font.render("游戏失败", True, BLACK)
        self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
        
        try:
            font = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 36)
        except:
            font = pygame.font.SysFont("SimHei", 36)
        text = font.render("按R键重新开始", True, BLACK)
        self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 + 50))
    
    def draw_level_complete(self):
        """绘制关卡完成画面"""
        try:
            font = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 74)
        except:
            font = pygame.font.SysFont("SimHei", 74)
        text = font.render("闯关成功", True, BLACK)
        self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
    
    def draw_platform(self, x, y, width, height):
        """绘制带有渐变和阴影效果的高台"""
        # 绘制阴影
        shadow_offset = 5
        pygame.draw.rect(self.screen, (50, 50, 50, 100), 
                        (x + shadow_offset, y + shadow_offset, width, height), 
                        border_radius=5)
        
        # 创建高台表面
        platform_surface = pygame.Surface((width, height))
        
        # 绘制渐变填充（从顶部深灰色到底部浅灰色）
        for py in range(height):
            gray_value = 100 + int((150 - 100) * (py / height))
            pygame.draw.line(platform_surface, (gray_value, gray_value, gray_value), 
                           (0, py), (width, py))
        
        # 添加顶部高光
        pygame.draw.rect(platform_surface, (200, 200, 200), (0, 0, width, 5))
        
        # 添加边缘线
        pygame.draw.rect(platform_surface, (80, 80, 80), (0, 0, width, height), 2)
        
        # 绘制到屏幕
        self.screen.blit(platform_surface, (x, y))
    
    def create_clouds(self):
        """创建云朵列表"""
        clouds = []
        for _ in range(5):
            cloud = {
                'x': random.randint(0, SCREEN_WIDTH),
                'y': random.randint(50, 200),
                'width': random.randint(80, 150),
                'height': random.randint(40, 80),
                'opacity': random.randint(150, 200)
            }
            clouds.append(cloud)
        return clouds
    
    def draw_clouds(self):
        """绘制云朵"""
        for cloud in self.clouds:
            # 创建云朵表面
            cloud_surface = pygame.Surface((cloud['width'], cloud['height']), pygame.SRCALPHA)
            
            # 绘制云朵形状（由多个圆形组成）
            center_y = cloud['height'] // 2
            circles = [
                (cloud['width'] * 0.25, center_y, cloud['height'] * 0.6),
                (cloud['width'] * 0.5, center_y - cloud['height'] * 0.1, cloud['height'] * 0.7),
                (cloud['width'] * 0.75, center_y, cloud['height'] * 0.6),
                (cloud['width'] * 0.5, center_y + cloud['height'] * 0.2, cloud['height'] * 0.5)
            ]
            
            for x, y, radius in circles:
                pygame.draw.circle(cloud_surface, (255, 255, 255, cloud['opacity']), 
                                 (int(x), int(y)), int(radius))
            
            # 绘制云朵到屏幕
            self.screen.blit(cloud_surface, (cloud['x'], cloud['y']))
    
    def restart(self):
        """重新开始游戏"""
        self.game_over = False
        self.level_complete = False
        self.player.reset()
        # 保留现有方块，只重新生成可用方块
        self.generate_blocks()

class Player:
    def __init__(self, game):
        self.game = game
        # 使用实际角色图片
        try:
            self.image = pygame.image.load("main_character.gif").convert_alpha()
            # 缩放图片到合适大小
            self.image = pygame.transform.scale(self.image, (40, 60))
        except Exception as e:
            # 如果图片加载失败，使用默认的绿色矩形
            print(f"加载角色图片失败: {e}")
            self.image = pygame.Surface((40, 60))
            self.image.fill(GREEN)
        
        self.rect = self.image.get_rect()
        self.reset()
        
        # 物理属性
        self.velocity_x = 0
        self.velocity_y = 0
        self.speed = 5
        self.jump_power = -12  # 调整跳跃力度
        self.on_ground = False
        self.acceleration = 0.5  # 加速度
        self.deceleration = 0.3  # 减速度
        self.air_control = 0.3  # 空中控制系数
        
        # 方块效果
        self.effects = {}
    
    def reset(self):
        """重置玩家位置"""
        self.rect.x = 150
        self.rect.y = 390  # 调整到左侧高台的顶部
        self.velocity_x = 0
        self.velocity_y = 0
        self.on_ground = True
        self.effects = {}
    
    def update(self):
        """更新玩家状态"""
        # 处理输入
        keys = pygame.key.get_pressed()
        
        # 实现惯性系统
        if self.on_ground:
            # 地面移动，有加速度
            if keys[pygame.K_LEFT]:
                self.velocity_x = max(self.velocity_x - self.acceleration, -self.speed)
            elif keys[pygame.K_RIGHT]:
                self.velocity_x = min(self.velocity_x + self.acceleration, self.speed)
            else:
                # 地面减速
                if self.velocity_x > 0:
                    self.velocity_x = max(self.velocity_x - self.deceleration, 0)
                elif self.velocity_x < 0:
                    self.velocity_x = min(self.velocity_x + self.deceleration, 0)
        else:
            # 空中移动，控制减弱
            if keys[pygame.K_LEFT]:
                self.velocity_x = max(self.velocity_x - self.air_control, -self.speed * 0.7)
            elif keys[pygame.K_RIGHT]:
                self.velocity_x = min(self.velocity_x + self.air_control, self.speed * 0.7)
        
        # 应用方块效果
        if 'slowdown' in self.effects:
            self.velocity_x *= 0.7  # 调整减速效果
        if 'speedup' in self.effects:
            self.velocity_x *= 1.3  # 调整加速效果
        
        # 应用重力
        self.velocity_y += GRAVITY * 0.8  # 调整重力强度
        
        # 更新位置
        self.rect.x += self.velocity_x
        self.rect.y += self.velocity_y
        
        # 碰撞检测
        self.check_collision()
    
    def check_collision(self):
        """检测碰撞"""
        # 重置效果
        self.effects = {}
        
        # 初始化为不在地面上
        self.on_ground = False
        
        # 左右边界碰撞
        if self.rect.x < 0:
            self.rect.x = 0
        # 移除右边界限制，允许玩家向右移动
        
        # 简单的地面检测：检查玩家下方是否有方块或高台
        # 先检查方块
        for block in self.game.blocks:
            # 检查玩家是否在方块上方且接近方块
            if (self.rect.bottom >= block.rect.top - 5 and 
                self.rect.bottom <= block.rect.top + 10 and
                self.rect.x + self.rect.width > block.rect.x and
                self.rect.x < block.rect.x + block.rect.width):
                # 玩家在方块上方，设置为在地面上
                if self.velocity_y >= 0:
                    self.rect.y = block.rect.y - self.rect.height
                    self.velocity_y = 0
                    self.on_ground = True
                    # 应用方块效果
                    if block.type == 'yellow':
                        self.effects['slowdown'] = True
                    elif block.type == 'blue':
                        self.effects['speedup'] = True
                    elif block.type == 'red':
                        block.explode()
                break  # 只需要检测到一个地面即可
        
        # 如果不在方块上，检查高台
        if not self.on_ground:
            # 左侧高台（较低，y=450）
            if (self.rect.x + self.rect.width > 100 and 
                self.rect.x < 250 and
                self.rect.bottom >= 450 - 5 and 
                self.rect.bottom <= 450 + 10):
                if self.velocity_y >= 0:
                    self.rect.y = 450 - self.rect.height
                    self.velocity_y = 0
                    self.on_ground = True
            
            # 右侧高台（较高，y=350）
            if (self.rect.x + self.rect.width > 800 and 
                self.rect.x < 950 and
                self.rect.bottom >= 350 - 5 and 
                self.rect.bottom <= 350 + 10):
                if self.velocity_y >= 0:
                    self.rect.y = 350 - self.rect.height
                    self.velocity_y = 0
                    self.on_ground = True
        
        # 侧面碰撞检测
        # 方块侧面碰撞
        for block in self.game.blocks:
            if self.rect.colliderect(block.rect):
                # 左侧碰撞
                if self.velocity_x < 0 and self.rect.left < block.rect.right:
                    self.rect.x = block.rect.x + block.rect.width
                    self.velocity_x = 0
                # 右侧碰撞
                elif self.velocity_x > 0 and self.rect.right > block.rect.left:
                    self.rect.x = block.rect.x - self.rect.width
                    self.velocity_x = 0
                # 底部碰撞（玩家从下方撞击方块）
                elif self.velocity_y < 0 and self.rect.top < block.rect.bottom:
                    self.rect.y = block.rect.y + block.rect.height
                    self.velocity_y = 0
        
        # 高台侧面碰撞（防止从下面穿过去）
        # 左侧高台碰撞（x=100, width=150, y=450, height=150）
        if (self.rect.x + self.rect.width > 100 and 
            self.rect.x < 250 and
            self.rect.y + self.rect.height > 450 and 
            self.rect.y < 600):
            # 左侧高台的右侧碰撞
            if self.velocity_x > 0 and self.rect.right <= 100 + 10:
                self.rect.x = 100 - self.rect.width
                self.velocity_x = 0
            # 左侧高台的左侧碰撞
            elif self.velocity_x < 0 and self.rect.left >= 250 - 10:
                self.rect.x = 250
                self.velocity_x = 0
            # 左侧高台的底部碰撞（从下方穿过）
            elif self.velocity_y < 0 and self.rect.top >= 600 - 10:
                self.rect.y = 600
                self.velocity_y = 0
        
        # 右侧高台碰撞（x=800, width=150, y=350, height=250）
        if (self.rect.x + self.rect.width > 800 and 
            self.rect.x < 950 and
            self.rect.y + self.rect.height > 350 and 
            self.rect.y < 600):
            # 右侧高台的右侧碰撞
            if self.velocity_x > 0 and self.rect.right <= 800 + 10:
                self.rect.x = 800 - self.rect.width
                self.velocity_x = 0
            # 右侧高台的左侧碰撞
            elif self.velocity_x < 0 and self.rect.left >= 950 - 10:
                self.rect.x = 950
                self.velocity_x = 0
            # 右侧高台的底部碰撞（从下方穿过）
            elif self.velocity_y < 0 and self.rect.top >= 600 - 10:
                self.rect.y = 600
                self.velocity_y = 0
    
    def jump(self):
        """跳跃"""
        # 优化跳跃逻辑，确保跳跃更可靠
        if self.on_ground:
            self.velocity_y = self.jump_power
            self.on_ground = False
            # 添加跳跃粒子效果
            self.game.add_particles(self.rect.centerx, self.rect.bottom, 8, GRAY, speed_range=3)
    
    def draw(self, camera_x, camera_y):
        """绘制玩家"""
        # 应用相机偏移
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        self.game.screen.blit(self.image, (draw_x, draw_y))

class Block:
    def __init__(self, game, x, y, block_type):
        self.game = game
        self.type = block_type
        self.color = BLOCK_TYPES[block_type]['color']
        
        # 创建带有渐变和高光效果的方块表面
        self.image = self.create_block_surface()
        
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        
        # 爆炸属性
        self.exploded = False
        self.explosion_timer = 0
        self.exploding = False
    
    def create_block_surface(self):
        """创建带有渐变和高光效果的方块表面"""
        surface = pygame.Surface((50, 50), pygame.SRCALPHA)
        
        # 绘制渐变填充（从左上角到右下角）
        for px in range(50):
            for py in range(50):
                # 计算渐变因子
                factor = (px + py) / (50 + 50)
                # 从亮色到暗色的渐变
                r = max(0, int(self.color[0] * (1 - factor * 0.3)))
                g = max(0, int(self.color[1] * (1 - factor * 0.3)))
                b = max(0, int(self.color[2] * (1 - factor * 0.3)))
                surface.set_at((px, py), (r, g, b))
        
        # 添加高光效果
        highlight_rect = pygame.Rect(5, 5, 40, 20)
        highlight_surface = pygame.Surface((40, 20), pygame.SRCALPHA)
        pygame.draw.rect(highlight_surface, (255, 255, 255, 50), (0, 0, 40, 20), border_radius=3)
        surface.blit(highlight_surface, (5, 5))
        
        # 添加边框
        pygame.draw.rect(surface, (0, 0, 0, 100), (0, 0, 50, 50), 2, border_radius=3)
        
        return surface
    
    def update(self):
        """更新方块状态"""
        if self.exploding:
            self.explosion_timer += 1
            if self.explosion_timer > 10:
                self.exploded = True
    
    def explode(self):
        """爆炸效果"""
        self.exploding = True
        # 添加爆炸粒子
        self.game.add_particles(self.rect.centerx, self.rect.centery, 20, RED, speed_range=8)
    
    def draw(self, camera_x, camera_y):
        """绘制方块"""
        # 应用相机偏移
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        
        if self.exploding:
            # 绘制爆炸效果
            explosion_size = (self.explosion_timer * 5, self.explosion_timer * 5)
            explosion_surface = pygame.Surface(explosion_size, pygame.SRCALPHA)
            pygame.draw.circle(explosion_surface, (255, 0, 0, 200), (explosion_size[0]//2, explosion_size[1]//2), explosion_size[0]//2)
            
            # 居中绘制爆炸
            x = draw_x + 25 - explosion_size[0]//2
            y = draw_y + 25 - explosion_size[1]//2
            self.game.screen.blit(explosion_surface, (x, y))
        else:
            # 绘制方块阴影
            shadow_offset = 3
            pygame.draw.rect(self.game.screen, (50, 50, 50, 100), 
                           (draw_x + shadow_offset, draw_y + shadow_offset, 50, 50), 
                           border_radius=3)
            
            # 绘制方块
            self.game.screen.blit(self.image, (draw_x, draw_y))
            
            # 添加方块类型标识（使用更美观的字体和位置）
            try:
                font = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 20)
            except:
                font = pygame.font.SysFont("Arial", 20)
            
            # 获取方块类型对应的字符
            if self.type == 'yellow':
                char = 'S'
            elif self.type == 'red':
                char = 'B'
            elif self.type == 'blue':
                char = 'F'
            
            # 绘制文字阴影
            text_shadow = font.render(char, True, (0, 0, 0, 100))
            self.game.screen.blit(text_shadow, (draw_x + 21, draw_y + 16))
            # 绘制文字
            text = font.render(char, True, (255, 255, 255))
            self.game.screen.blit(text, (draw_x + 20, draw_y + 15))

class Door:
    def __init__(self, game):
        self.game = game
        self.image = pygame.Surface((60, 100))
        self.image.fill(BLUE)
        self.rect = self.image.get_rect()
        self.rect.x = 870
        self.rect.y = 250
    
    def draw(self, camera_x, camera_y):
        """绘制门"""
        # 应用相机偏移
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        self.game.screen.blit(self.image, (draw_x, draw_y))
    
    def check_collision(self, player):
        """检测玩家是否到达门"""
        return self.rect.colliderect(player.rect)

if __name__ == "__main__":
    game = Game()
    game.run()