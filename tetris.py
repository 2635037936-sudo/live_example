# -*- coding: utf-8 -*-
"""俄罗斯方块小游戏

操作说明:
    ←/→  : 左右移动
    ↓    : 加速下落
    ↑    : 旋转
    空格  : 直接落底
    P    : 暂停/继续
    R    : 游戏结束后重新开始
    ESC  : 退出游戏
"""
import random
import sys

import pygame

# ---------- 基本配置 ----------
CELL = 30                 # 每个格子的像素大小
COLS, ROWS = 10, 20       # 棋盘列数、行数
BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
SIDE_W = 180              # 右侧信息栏宽度
MARGIN = 20
WIN_W = BOARD_W + SIDE_W + MARGIN * 3
WIN_H = BOARD_H + MARGIN * 2
FPS = 60

# ---------- 颜色 ----------
BLACK = (18, 18, 24)
GRID_LINE = (40, 40, 52)
WHITE = (235, 235, 235)
GRAY = (130, 130, 140)

# 7 种方块的形状(4x4 矩阵)与颜色
SHAPES = {
    "I": [[(0, 1), (1, 1), (2, 1), (3, 1)], (0, 240, 240)],
    "O": [[(1, 0), (2, 0), (1, 1), (2, 1)], (240, 240, 0)],
    "T": [[(1, 0), (0, 1), (1, 1), (2, 1)], (160, 0, 240)],
    "S": [[(1, 0), (2, 0), (0, 1), (1, 1)], (0, 240, 0)],
    "Z": [[(0, 0), (1, 0), (1, 1), (2, 1)], (240, 0, 0)],
    "J": [[(0, 0), (0, 1), (1, 1), (2, 1)], (0, 0, 240)],
    "L": [[(2, 0), (0, 1), (1, 1), (2, 1)], (240, 160, 0)],
}

# 每消除的行数对应的得分
LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}


class Piece:
    """一个正在下落的方块"""

    def __init__(self, kind=None):
        self.kind = kind or random.choice(list(SHAPES))
        self.cells, self.color = SHAPES[self.kind]
        self.cells = list(self.cells)
        self.x, self.y = 3, -1  # 出生位置(棋盘顶部中间)

    def blocks(self, dx=0, dy=0, cells=None):
        """返回方块各格子的棋盘坐标"""
        cells = cells if cells is not None else self.cells
        return [(self.x + cx + dx, self.y + cy + dy) for cx, cy in cells]

    def rotated_cells(self):
        """顺时针旋转后的相对坐标(O 型不旋转)"""
        if self.kind == "O":
            return self.cells
        # 以 4x4(I 型)或 3x3 矩阵为基准旋转
        size = 4 if self.kind == "I" else 3
        return [(size - 1 - cy, cx) for cx, cy in self.cells]


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.piece = Piece()
        self.next_piece = Piece()
        self.score = 0
        self.lines = 0
        self.level = 1
        self.fall_interval = 800  # 毫秒
        self.fall_timer = 0
        self.game_over = False
        self.paused = False

    # ---------- 逻辑 ----------
    def valid(self, positions):
        for x, y in positions:
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.board[y][x] is not None:
                return False
        return True

    def move(self, dx, dy):
        if self.valid(self.piece.blocks(dx, dy)):
            self.piece.x += dx
            self.piece.y += dy
            return True
        return False

    def rotate(self):
        cells = self.piece.rotated_cells()
        # 旋转后若出界/碰撞，尝试左右平移一两格(踢墙)
        for dx in (0, -1, 1, -2, 2):
            if self.valid(self.piece.blocks(dx, 0, cells)):
                self.piece.cells = cells
                self.piece.x += dx
                return

    def hard_drop(self):
        while self.move(0, 1):
            self.score += 2
        self.lock_piece()

    def lock_piece(self):
        """方块落地，固定到棋盘并生成新方块"""
        for x, y in self.piece.blocks():
            if y < 0:  # 堆到顶了
                self.game_over = True
                return
            self.board[y][x] = self.piece.color
        self.clear_lines()
        self.piece = self.next_piece
        self.next_piece = Piece()
        if not self.valid(self.piece.blocks()):
            self.game_over = True

    def clear_lines(self):
        remain = [row for row in self.board if any(c is None for c in row)]
        cleared = ROWS - len(remain)
        if cleared:
            self.board = [[None] * COLS for _ in range(cleared)] + remain
            self.lines += cleared
            self.score += LINE_SCORES[cleared] * self.level
            # 每消 10 行升一级，下落速度加快
            self.level = self.lines // 10 + 1
            self.fall_interval = max(100, 800 - (self.level - 1) * 70)

    def update(self, dt):
        if self.game_over or self.paused:
            return
        self.fall_timer += dt
        if self.fall_timer >= self.fall_interval:
            self.fall_timer = 0
            if not self.move(0, 1):
                self.lock_piece()


# ---------- 绘制 ----------
def draw_cell(screen, px, py, color):
    rect = pygame.Rect(px, py, CELL, CELL)
    pygame.draw.rect(screen, color, rect.inflate(-2, -2), border_radius=4)
    # 高光让方块更有立体感
    light = tuple(min(255, c + 60) for c in color)
    pygame.draw.rect(screen, light, (px + 4, py + 4, CELL - 8, 5), border_radius=2)


def draw(screen, game, fonts):
    screen.fill(BLACK)
    board_x, board_y = MARGIN, MARGIN

    # 棋盘背景与网格
    pygame.draw.rect(screen, (28, 28, 36), (board_x, board_y, BOARD_W, BOARD_H))
    for c in range(COLS + 1):
        x = board_x + c * CELL
        pygame.draw.line(screen, GRID_LINE, (x, board_y), (x, board_y + BOARD_H))
    for r in range(ROWS + 1):
        y = board_y + r * CELL
        pygame.draw.line(screen, GRID_LINE, (board_x, y), (board_x + BOARD_W, y))

    # 已固定的方块
    for ry, row in enumerate(game.board):
        for cx, color in enumerate(row):
            if color:
                draw_cell(screen, board_x + cx * CELL, board_y + ry * CELL, color)

    # 当前方块
    if not game.game_over:
        for x, y in game.piece.blocks():
            if y >= 0:
                draw_cell(screen, board_x + x * CELL, board_y + y * CELL, game.piece.color)

    # ----- 右侧信息栏 -----
    sx = board_x + BOARD_W + MARGIN
    title_font, font, small = fonts
    screen.blit(title_font.render("TETRIS", True, WHITE), (sx, board_y))

    def label(text, value, y):
        screen.blit(small.render(text, True, GRAY), (sx, y))
        screen.blit(font.render(str(value), True, WHITE), (sx, y + 22))

    label("SCORE", game.score, board_y + 60)
    label("LINES", game.lines, board_y + 130)
    label("LEVEL", game.level, board_y + 200)

    # 下一个方块预览
    screen.blit(small.render("NEXT", True, GRAY), (sx, board_y + 270))
    for cx, cy in game.next_piece.cells:
        draw_cell(screen, sx + cx * CELL, board_y + 300 + cy * CELL, game.next_piece.color)

    # 操作提示
    tips = ["← → move", "↑ rotate", "↓ soft drop", "SPACE drop", "P pause", "ESC quit"]
    for i, t in enumerate(tips):
        screen.blit(small.render(t, True, GRAY), (sx, board_y + 420 + i * 24))

    # 暂停 / 结束遮罩
    if game.paused or game.game_over:
        overlay = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (board_x, board_y))
        msg = "GAME OVER" if game.game_over else "PAUSED"
        text = title_font.render(msg, True, WHITE)
        screen.blit(text, text.get_rect(center=(board_x + BOARD_W // 2, board_y + BOARD_H // 2 - 20)))
        sub = "Press R to restart" if game.game_over else "Press P to resume"
        text2 = font.render(sub, True, GRAY)
        screen.blit(text2, text2.get_rect(center=(board_x + BOARD_W // 2, board_y + BOARD_H // 2 + 25)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("俄罗斯方块 Tetris")
    clock = pygame.time.Clock()
    fonts = (
        pygame.font.SysFont("menlo", 34, bold=True),
        pygame.font.SysFont("menlo", 24, bold=True),
        pygame.font.SysFont("menlo", 16),
    )
    game = Game()

    # 按住方向键时的自动重复移动
    pygame.key.set_repeat(180, 60)

    while True:
        dt = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_p and not game.game_over:
                    game.paused = not game.paused
                if event.key == pygame.K_r and game.game_over:
                    game.reset()
                if game.game_over or game.paused:
                    continue
                if event.key == pygame.K_LEFT:
                    game.move(-1, 0)
                elif event.key == pygame.K_RIGHT:
                    game.move(1, 0)
                elif event.key == pygame.K_DOWN:
                    if game.move(0, 1):
                        game.score += 1
                elif event.key == pygame.K_UP:
                    game.rotate()
                elif event.key == pygame.K_SPACE:
                    game.hard_drop()

        game.update(dt)
        draw(screen, game, fonts)
        pygame.display.flip()


if __name__ == "__main__":
    main()
