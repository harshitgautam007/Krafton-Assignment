# config.py
import pygame

# Network Settings
HOST = '127.0.0.1'
PORT = 5555
BUF_SIZE = 4096

# CRITICAL FIX: Latency is 200ms, so we must interpolate at least >200ms in the past.
LATENCY_MS = 200 
INTERPOLATION_OFFSET = 0.3  # Set to 300ms (0.3s) to cover the latency gap

# Game Settings
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PLAYER_SIZE = 20
COIN_SIZE = 10
PLAYER_SPEED = 5
TPS = 30  
FPS = 60  

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 215, 0)