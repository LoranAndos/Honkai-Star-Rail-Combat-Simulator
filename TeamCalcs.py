"""
TeamBenchmark.py
================
Define multiple teams below, each with their own builds, then run either:
  - SINGLE mode: one sim run per team, results printed immediately
  - MULTI  mode: N runs per team, prints average + per-char DPAV breakdown

Toggle between modes and configure runs at the top of the SETTINGS section.

BATTLE SHEETS: for every team the FIRST battle is also written to its own combat log (in MULTI mode too) and
all logs are converted into one Excel workbook (TeamCalcs_BattleSheets.xlsx) with one tab per team: builds,
stats, every unit turn, every hit and every buff. See the "Battle sheets" settings below.
"""

# ============================================================
# ── IMPORTS ─────────────────────────────────────────────────
# ============================================================
import logging
import math
import os
import re
import time

# Import character/lightcone/relic/planar modules
# Adjust paths to match your project layout
from Characters.Abundance.HuoHuo import HuoHuo
from Characters.Abundance.Lingsha import Lingsha
from Characters.Destruction.Saber import Saber
from Characters.Destruction.Gilgamesh import Gilgamesh
from Characters.Destruction.Ellen import Ellen
from Characters.Harmony.RuanMei import RuanMei
from Characters.Harmony.Tribbie import Tribbie
from Characters.Harmony.Robin import Robin
from Characters.Harmony.Sparkle import Sparkle
from Characters.Harmony.Sunday import Sunday
from Characters.Harmony.AstraYao import AstraYao
from Characters.Elation.ElationMC import ElationMC
from Characters.Elation.Pearl import Pearl
from Characters.Elation.Yao_Guang import YaoGuang
from Characters.Elation.AventurineWaveflair import AventurineWaveflair
from Characters.Elation.AeonAha import AeonAha
from Characters.Nihility.MortenaxBlade import MortenaxBlade
from Characters.Elation import AventurineWaveflair
from Characters.Elation.AeonAha import AeonAha
from Characters.Elation.SilverWolf999 import SilverWolf999
from Characters.Elation.Sparxie import Sparxie
from Characters.Hunt.Ashveil import Ashveil
from Characters.Remembrance.RobinSummeretto import RobinSummeretto
from Combat_Simulator import startSimulator
import inspect
# startSimulator(resultTeam=...) hands back the whole team of the run, including memosprites it attached itself (Robin's Summer Songbirds)
_SIM_HAS_RESULT_TEAM = "resultTeam" in inspect.signature(startSimulator).parameters
from MainFunctions import *
from Enemy import EnemyModule, EnemyType, FINITE_ENEMY_HP
from Attributes import *
from RelicStats import RelicStats
import Relics
import Lightcones
import Planars

# ... add more imports as needed


# ============================================================
# ── SETTINGS ────────────────────────────────────────────────
# ============================================================

MODE       = "MULTI"   # "SINGLE" or "MULTI"
NUM_RUNS   = 100       # only used in MULTI mode
CYCLES     = 5          # cycle limit for every run
OUTPUT_LOG = True      # set True to write a .log file for a single run (per-team, via Combat_Simulator)

# Anchored to this script's own directory (not the process's current working
# directory) so the log always lands next to TeamCalcs.py regardless of where
# the script is launched from (e.g. an IDE's "run" button often uses a
# different cwd than a terminal would).
LOG_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Output")

# ── Battle sheets ────────────────────────────────────────────
# For EVERY team the first battle is logged (also in MULTI mode, where all other runs stay silent) and the
# logs are converted into one Excel workbook with one tab per team. Needs:  pip install xlsxwriter
BATTLE_SHEET       = True
BATTLE_SHEET_FILE  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TeamCalcs_BattleSheets.xlsx")
BATTLE_LOG_FOLDER  = os.path.join(LOG_FOLDER, "BattleLogs")   # one .log per team (about 10 MB each)
KEEP_LOGS          = True    # False = delete the per-team .log files again once the workbook has been written

# Enemy setup — shared across all teams
EnemyElement = Element.ICE
FiveEnemyModule = EnemyModule(5, [95, 95, 95, 95, 95], [EnemyType.ADD, EnemyType.ELITE, EnemyType.BOSS, EnemyType.ADD, EnemyType.ADD], [110, 130, 158.4, 110, 110], [20, 100, 160, 20, 20], atkRatio, [EnemyElement], [1]) # 5 enemyModule
ThreeEnemyModule = EnemyModule(3, [95, 95, 95], [EnemyType.ELITE, EnemyType.BOSS, EnemyType.ELITE], [130, 158.4, 130], [100, 160, 100], atkRatio, [EnemyElement], [1]) # 3 enemyModule
TwoEnemyModule = EnemyModule(2, [95, 95], [EnemyType.ELITE, EnemyType.BOSS], [130, 158.4], [100, 160], atkRatio, [EnemyElement], [1]) # 2 enemyModule

ENEMY_MODULE = ThreeEnemyModule

# ============================================================
# ── TEAM DEFINITIONS ────────────────────────────────────────
# Each team is a dict with:
#   "name"    : label printed in results
#   "factory" : zero-argument callable that returns (s1, s2, s3, s4)
#               Build characters fresh here — relics/LCs go inside.
# ============================================================


def team_Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_Sunday_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 8, 13, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ATK_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = Sunday(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_MortenaxBlade_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = MortenaxBlade(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_Sparkle_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = Sparkle(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_SRobin_Sunday_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 8, 13, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ATK_PERCENT))
    s2 = RobinSummeretto(1, Role.SUP1, 1, eidolon=0)
    s3 = Sunday(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_SRobin_MortenaxBlade_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = RobinSummeretto(1, Role.SUP1, 1, eidolon=0)
    s3 = MortenaxBlade(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_SRobin_Sparkle_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = RobinSummeretto(1, Role.SUP1, 1, eidolon=0)
    s3 = Sparkle(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e2s1Ellen_AstraYao_e1s0SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=2)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=1)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e2s1Ellen_AstraYao_e1s0Sunday_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=2, subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 8, 13, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ATK_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = Sunday(2, Role.SUP2, 1, eidolon=1)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e2s1Ellen_AstraYao_e1s0Sparkle_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=2)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = Sparkle(2, Role.SUP2, 1, eidolon=1)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_SRobin_Lingsha():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = Lingsha(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e0s0Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, lc=Lightcones.Destruction.OnTheFallOfAnAeon.OnTheFallOfAnAeon(Role.DPS,5))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e1s0Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=1, lc=Lightcones.Destruction.OnTheFallOfAnAeon.OnTheFallOfAnAeon(Role.DPS,5))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e1s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=1)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e2s0Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=2, lc=Lightcones.Destruction.OnTheFallOfAnAeon.OnTheFallOfAnAeon(Role.DPS,5))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e2s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=2)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e3s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=3)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e4s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=4)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e5s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=5)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_e6s1Ellen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=6)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_GlacialForestEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, r1=Relics.HunterOfGlacialForest.HunterOfGlacialForest(Role.DPS,4,Element.ICE))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_MusketeerEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, r1=Relics.MusketeerOfWildWheat.MusketeerOfWildWheat(Role.DPS,4))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_RutilantEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, pl=Planars.RutilantArena.RutilantArena(Role.DPS), subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 12, 10, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ATK_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_DhilLCEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, lc=Lightcones.Destruction.BrighterThanTheSun.BrighterThanTheSun(Role.DPS,1), subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 9, 12, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ATK_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_GilgameshLCEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, lc=Lightcones.Destruction.IAmAsYouBehold.IAmAsYouBehold(Role.DPS,1))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_SecretVowEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, lc=Lightcones.Destruction.ASecretVow.ASecretVow(Role.DPS,5))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_ATKOrbEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 15, 6, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.ATK_PERCENT, StatTypes.ATK_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_ErrRopeEllen_AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0, subs = RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 15, 6, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ERR_PERCENT))
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_e0s1AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0, lc=Lightcones.Harmony.ShineBrightLikeHer.ShineBrightLikeHer(Role.SUP1,1))
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_e1s0AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=1)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_e1s1AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=1, lc=Lightcones.Harmony.ShineBrightLikeHer.ShineBrightLikeHer(Role.SUP1,1))
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_e2s0AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=2)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_e2s1AstraYao_SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=2, lc=Lightcones.Harmony.ShineBrightLikeHer.ShineBrightLikeHer(Role.SUP1,1))
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_e0s1SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0, lc=Lightcones.Remembrance.RiseAndSing.RiseAndSing(Role.SUP2,1))
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_e1s0SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=1)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_e1s1SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=1, lc=Lightcones.Remembrance.RiseAndSing.RiseAndSing(Role.SUP2,1))
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_e2s0SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=2)
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4

def team_Ellen_AstraYao_e2s1SRobin_Huohuo():

    s1 = Ellen(0, Role.DPS,   1, eidolon=0)
    s2 = AstraYao(1, Role.SUP1, 1, eidolon=0)
    s3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=2, lc=Lightcones.Remembrance.RiseAndSing.RiseAndSing(Role.SUP2,1))
    s4 = HuoHuo(3, Role.SUS,   1, eidolon=0)
    return s1, s2, s3, s4



# ── Register teams here ──────────────────────────────────────
TEAMS = [
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | Sunday e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_Sunday_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | MortenaxBlade e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_MortenaxBlade_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | Sparkle e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_Sparkle_Huohuo},
    {"name": "Ellen e0s1 | SRobin e0s0 | Sunday e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_SRobin_Sunday_Huohuo},
    {"name": "Ellen e0s1 | SRobin e0s0 | MortenaxBlade e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_SRobin_MortenaxBlade_Huohuo},
    {"name": "Ellen e0s1 | SRobin e0s0 | Sparkle e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_SRobin_Sparkle_Huohuo},
    {"name": "Ellen e2s1 | Astra Yao e0s0 | SRobin e1s0 | HuoHuo e0s0",
     "factory": team_e2s1Ellen_AstraYao_e1s0SRobin_Huohuo},
    {"name": "Ellen e2s1 | Astra Yao e0s0 | Sunday e1s0 | HuoHuo e0s0",
     "factory": team_e2s1Ellen_AstraYao_e1s0Sunday_Huohuo},
    {"name": "Ellen e2s1 | Astra Yao e0s0 | Sparkle e1s0 | HuoHuo e0s0",
     "factory": team_e2s1Ellen_AstraYao_e1s0Sparkle_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e0s0 | Lingsha e0s0",
     "factory": team_Ellen_AstraYao_SRobin_Lingsha},
    {"name": "Ellen e0s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e0s0Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e1s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e1s0Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e1s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e1s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e2s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e2s0Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e2s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e2s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e3s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e3s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e4s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e4s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e5s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e5s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e6s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_e6s1Ellen_AstraYao_SRobin_Huohuo},
    {"name": "GlacialForestEllen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_GlacialForestEllen_AstraYao_SRobin_Huohuo},
    {"name": "MusketeerEllen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_MusketeerEllen_AstraYao_SRobin_Huohuo},
    {"name": "RutilantArenaEllen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_RutilantEllen_AstraYao_SRobin_Huohuo},
    {"name": "DhilLCEllen e0s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_DhilLCEllen_AstraYao_SRobin_Huohuo},
    {"name": "GilgameshLCEllen e0s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_GilgameshLCEllen_AstraYao_SRobin_Huohuo},
    {"name": "SecretVowEllen e0s0 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_SecretVowEllen_AstraYao_SRobin_Huohuo},
    {"name": "ATKOrbEllen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_ATKOrbEllen_AstraYao_SRobin_Huohuo},
    {"name": "ErrRopeEllen e0s1 | Astra Yao e0s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_ErrRopeEllen_AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s1 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_e0s1AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e1s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_e1s0AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e1s1 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_e1s1AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e2s0 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_e2s0AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e2s1 | SRobin e0s0 | HuoHuo e0s0",
     "factory": team_Ellen_e2s1AstraYao_SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e0s1 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_e0s1SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e1s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_e1s0SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e1s1 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_e1s1SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e2s0 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_e2s0SRobin_Huohuo},
    {"name": "Ellen e0s1 | Astra Yao e0s0 | SRobin e2s1 | HuoHuo e0s0",
     "factory": team_Ellen_AstraYao_e2s1SRobin_Huohuo},
]


# ============================================================
# ── RUNNER ──────────────────────────────────────────────────
# ============================================================

def _parse_dpav(result_str: str) -> float:
    """Extract the DPAV float from startSimulator's return string."""
    return float(result_str.split("DPAV: ")[1].split(" |")[0])

class _Tee:
    """Writes lines to both stdout and a log file.

    NOTE: this deliberately does NOT use Python's `logging` module.
    Combat_Simulator.py calls `logging.disable(logging.CRITICAL)` whenever
    startSimulator() runs with outputLog=False (which is every run in MULTI
    mode) — logging.disable() is a global, process-wide switch that stays
    in effect until something calls logging.disable(logging.NOTSET). That
    silently killed every logging.critical() call TeamCalcs made after the
    first simulation run. Writing directly to our own file sidesteps that
    entanglement entirely.
    """
    def __init__(self, filename: str):
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        self.filename = os.path.abspath(filename)
        self._file = open(self.filename, "w", encoding="utf-8", buffering=1)  # line-buffered

    def log(self, msg: str = ""):
        print(msg)
        self._file.write(str(msg) + "\n")
        self._file.flush()
        os.fsync(self._file.fileno())

    def close(self):
        self._file.close()


def _log_filename(teams, cycles, num_runs=None, mode="SINGLE") -> str:
    teamInfo = f"{len(teams)}Teams"
    runsInfo = f"_{num_runs}Runs" if num_runs is not None else ""
    return f"{LOG_FOLDER}/TeamCalcs_{mode}_{teamInfo}_{cycles}Cycles{runsInfo}.log"


# ── Battle sheets: per-team log of the first battle -> one Excel tab per team ─────────────────────────────

def _battle_log_path(team_index: int, team_name: str) -> str:
    """Unique log file per team (team_index is 1-based), so no team ever overwrites another one's log."""
    safe = re.sub(r"[^\w.+-]+", "_", team_name).strip("_")[:90]
    return os.path.join(BATTLE_LOG_FOLDER, f"{team_index:02d}_{safe}.log")


def _build_battle_sheets(entries: list, tee=None) -> None:
    """Convert the per-team logs [(team_index, team_name, log_path), ...] into BATTLE_SHEET_FILE.

    Never raises: the DPAV results are the main product and must not be lost because of the sheets.
    """
    say = tee.log if tee is not None else print
    if not entries:
        return
    try:
        from BattleSheet import build_battle_workbook
    except Exception as e:  # noqa: BLE001
        say(f"\n  Battle sheets skipped (could not import BattleSheet.py): {e}")
        return

    errors = []
    t0 = time.time()
    out = BATTLE_SHEET_FILE
    try:
        try:
            build_battle_workbook(entries, out, errors=errors)
        except RuntimeError as e:                      # xlsxwriter missing
            say(f"\n  Battle sheets skipped: {e}")
            return
        except Exception as e:                         # most likely the workbook is still open in Excel
            if not (isinstance(e, OSError) or type(e).__name__ in ("FileCreateError", "XlsxFileError")):
                raise
            root, ext = os.path.splitext(BATTLE_SHEET_FILE)
            out = f"{root}_{time.strftime('%H%M%S')}{ext}"
            say(f"\n  Could not write {BATTLE_SHEET_FILE} (open in Excel?) - writing {out} instead")
            errors.clear()
            build_battle_workbook(entries, out, errors=errors)
    except Exception as e:  # noqa: BLE001
        import traceback
        say(f"\n  Battle sheets failed: {e}")
        say(traceback.format_exc())
        return

    say(f"\n  Battle sheets written to: {out}  ({len(entries) - len(errors)} tab(s), {time.time() - t0:.0f}s)")
    for msg in errors:
        say(f"    ! skipped {msg}")
    if not KEEP_LOGS:
        failed = {m.split(" ", 1)[0] for m in errors}
        removed = 0
        for idx, _name, path in entries:
            if f"#{idx}" in failed:
                continue                               # keep the log of a team that could not be converted
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
        say(f"  KEEP_LOGS is off: removed {removed} log file(s) from {BATTLE_LOG_FOLDER}")


def _95_margin_of_error_pct(values: list, mean: float) -> float:
    """95% confidence-interval margin of error, expressed as a percent of the
    mean (i.e. 'the true mean is avg +/- X%' at 95% confidence).

    Uses the normal approximation (z = 1.96), which is standard for the
    sample sizes typical of these runs (n >= ~30). Returns 0.0 if there's
    no variance to measure (n < 2 or mean == 0).
    """
    n = len(values)
    if n < 2 or mean == 0:
        return 0.0
    mean_val = sum(values) / n
    variance = sum((v - mean_val) ** 2 for v in values) / (n - 1)  # sample variance
    stderr = math.sqrt(variance / n)
    margin = 1.96 * stderr
    return margin / mean * 100


# ── Google Sheet export (matches the "Pearl Sheet" layout exactly) ─────
#
# Coordinates below are taken directly from the sheet's own gridlines:
#   Team 1: header row 8,  columns G–N
#   Team 2: header row 8,  columns R–Y   (+11 columns from Team 1)
#   Team 3: header row 24, columns G–N   (+16 rows from Team 1)
#   Team 4: header row 24, columns R–Y
# i.e. a 2-teams-per-row grid, each block 8 columns wide / 16 rows tall.
# If you add more than 4 teams to one MULTI run, it keeps extending the
# grid downward (row 40 for teams 5/6, etc.) — extend your sheet template
# to match, or only paste the first 4 teams' blocks.

def _sheet_team_anchor(team_index: int) -> tuple:
    """Return (row_base, col_base) for team_index (0-based). row_base is
    the header row (e.g. 8 for Team 1); col_base is the first column of
    that team's 8-column-wide block (7 = 'G', 18 = 'R')."""
    grid_row = team_index // 2
    grid_col = team_index % 2
    row_base = 8 + grid_row * 16
    col_base = 7 + grid_col * 11
    return row_base, col_base


# ── Cell styling (font, fill, alignment) for the sheet export ───────────
SHEET_FONT_NAME = "Lexend"
SHEET_FONT_COLOR = "FFFFFFFF"    # white
SHEET_FILL_COLOR = "FF404754"    # background

SHEET_FONT_SIZE_STATS = 10       # Average / Min / Max DPAV
SHEET_FONT_SIZE_MARGIN = 9       # DPAV Error Margin
SHEET_FONT_SIZE_TYPES = 8        # damage-type distribution cells
SHEET_FONT_SIZE_OVERKILL = 10    # total + per-enemy overkill
SHEET_FONT_SIZE_CHAR_LIST = 7    # bottom-right per-character avg DPAV


def export_sheet_xlsx(all_results: list, filename: str = "TeamCalcs_SheetExport.xlsx",
                       max_enemies: int = 5) -> str:
    """Write an .xlsx that mirrors the Pearl Sheet's exact cell layout and
    merges, one block per team. Because the merges match the destination
    sheet 1-for-1, copying a team's block from this file and pasting it
    into the real sheet won't trigger an unmerge — the incoming paste
    already has the same merged shape, so Sheets has nothing to reconcile.

    No header labels, titles, or icons are written (those already exist
    in the destination sheet's template) — only the values that change
    from run to run, styled to match: Lexend font, white text on a
    #404754 background, centered with text wrap, and font sizes that vary
    by cell category (see the SHEET_FONT_SIZE_* constants above).
    """
    try:
        import openpyxl
        from openpyxl.utils import get_column_letter
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError as e:
        raise RuntimeError(
            "openpyxl is required for the .xlsx export. Install it with:\n"
            "    pip install openpyxl"
        ) from e

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet Export"

    fill = PatternFill(fill_type="solid", fgColor=SHEET_FILL_COLOR)
    alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def style_cell(cell, size):
        cell.font = Font(name=SHEET_FONT_NAME, size=size, color=SHEET_FONT_COLOR)
        cell.fill = fill
        cell.alignment = alignment

    def merge_and_set(row, col_start, col_span, row_span, value, size):
        c1 = get_column_letter(col_start)
        c2 = get_column_letter(col_start + col_span - 1)
        ws.merge_cells(f"{c1}{row}:{c2}{row + row_span - 1}")
        cell = ws[f"{c1}{row}"]
        cell.value = value
        style_cell(cell, size)

    for i, r in enumerate(all_results):
        row_base, col_base = _sheet_team_anchor(i)
        char_names = r["char_names"][:4]      # the sheet layout has room for the 4 team slots only (memosprites are in the log summary)

        # Stats row: avg / min / max (size 10), margin (size 9)
        # Written as text (not numeric) so a narrow destination column
        # wraps instead of collapsing to "###".
        stats_row = row_base + 1
        merge_and_set(stats_row, col_base + 0, 2, 1, f"{r['avg']:.3f}", SHEET_FONT_SIZE_STATS)
        merge_and_set(stats_row, col_base + 2, 2, 1, f"{r['min']:.3f}", SHEET_FONT_SIZE_STATS)
        merge_and_set(stats_row, col_base + 4, 2, 1, f"{r['max']:.3f}", SHEET_FONT_SIZE_STATS)
        merge_and_set(stats_row, col_base + 6, 2, 1, f"error margin: +/-{r['moe_pct']:.2f}%", SHEET_FONT_SIZE_MARGIN)

        # 3 damage-type rows, each a 2-row x 2-col merge per character
        top_types_per_char = [r["char_top_types"].get(name, []) for name in char_names]
        for rank in range(3):
            type_row = row_base + 4 + rank * 2
            for ci, (name, top_types) in enumerate(zip(char_names, top_types_per_char)):
                col_start = col_base + ci * 2
                if rank < len(top_types):
                    atk_type, avg_val, type_pct = top_types[rank]
                    text = f"- {atk_type.name}  avg DMG: {avg_val:.3f}  ({type_pct:.1f}% of {name}'s DMG)"
                else:
                    text = "/"
                merge_and_set(type_row, col_start, 2, 2, text, SHEET_FONT_SIZE_TYPES)

        # Overkill row: total + up to max_enemies enemies, single columns,
        # each merged with the row directly below it. Also written as text.
        overkill_row = row_base + 11
        merge_and_set(
            overkill_row, col_base, 1, 2,
            f"{r['avg_overkill_total']:.1f}" if r["avg_overkill_per_enemy"] else "/",
            SHEET_FONT_SIZE_OVERKILL,
        )
        for e in range(max_enemies):
            val = f"{r['avg_overkill_per_enemy'][e]:.1f}" if e < len(r["avg_overkill_per_enemy"]) else "/"
            merge_and_set(overkill_row, col_base + 1 + e, 1, 2, val, SHEET_FONT_SIZE_OVERKILL)

        # Character DPAV list: name + value, rows row_base+10..+13, last 2 cols
        name_col = col_base + 6
        val_col = col_base + 7
        for ci, name in enumerate(char_names):
            dpavs = r["char_dpavs"][name]
            avg_c = sum(dpavs) / len(dpavs) if dpavs else 0.0
            list_row = row_base + 10 + ci
            c1 = ws.cell(row=list_row, column=name_col, value=name)
            c2 = ws.cell(row=list_row, column=val_col, value=f"{avg_c:.3f}")
            style_cell(c1, SHEET_FONT_SIZE_CHAR_LIST)
            style_cell(c2, SHEET_FONT_SIZE_CHAR_LIST)

    wb.save(filename)
    return filename


def run_single(teams, cycles, enemy_module, output_log):
    """One run per team, in the order the teams were defined (no sorting)."""
    separator = "=" * 70
    tee = _Tee(_log_filename(teams, cycles, mode="SINGLE"))
    print(f"Logging to: {tee.filename}")

    try:
        tee.log(f"\n{separator}\n  SINGLE MODE  |  {cycles} cycles  |  {len(teams)} team(s)\n{separator}")

        battle_entries = []
        for ti, team in enumerate(teams, 1):
            s1, s2, s3, s4 = team["factory"]()
            log_path = _battle_log_path(ti, team["name"]) if BATTLE_SHEET else None
            result = startSimulator(
                cycleLimit=cycles,
                s1=s1, s2=s2, s3=s3, s4=s4,
                outputLog=output_log or BATTLE_SHEET,
                enemyModule=enemy_module,
                logPath=log_path,
            )
            if BATTLE_SHEET:
                battle_entries.append((ti, team["name"], log_path))
            dpav = _parse_dpav(result)
            sp_info = " | ".join(result.split(" | ")[1:])  # SP Used / SP Gain
            tee.log(f"\n  {team['name']}")
            tee.log(f"  DPAV: {dpav:.3f}  |  {sp_info}")

        if BATTLE_SHEET:
            _build_battle_sheets(battle_entries, tee)

        tee.log(f"\n{separator}\n")
    except Exception:
        import traceback
        tee.log("\n!!! ERROR during run_single — partial results above are still valid !!!")
        tee.log(traceback.format_exc())
        raise
    finally:
        tee.close()

    print(f"\nLog written to {tee.filename}")


def run_multi(teams, num_runs, cycles, enemy_module):
    """N runs per team, in the order the teams were defined (no sorting by DPAV).

    Reports mean DPAV and per-character breakdown, plus:
      - 95% confidence-interval margin of error on team DPAV (in percent)
      - average overkill DMG per enemy and total (when finite-HP mode is on)
      - each character's average damage distribution across their 3 highest
        AtkType damage categories (Basic/Skill/Ult/FUA/etc.)
    """
    av_limit = cycles * 100 + 50
    separator = "=" * 70
    tee = _Tee(_log_filename(teams, cycles, num_runs=num_runs, mode="MULTI"))

    print(f"Logging to: {tee.filename}")
    try:
        tee.log(f"\n{separator}\n  MULTI MODE  |  {num_runs} runs  |  {cycles} cycles  |  {len(teams)} team(s)\n{separator}")

        all_results = []
        battle_entries = []      # (team_index, team_name, log_path) of the first battle of every team
        sheets_done = False

        for team_index, team in enumerate(teams, 1):
            team_dpavs = []
            char_dpavs = {}      # char_name -> list[float]
            char_dmg_dcts = {}   # char_name -> list[dict[AtkType, float]]  (one dmgDct snapshot per run)
            char_names = []

            enemy_overkills = []  # list[list[float]], one list of per-enemy overkill per run
            enemy_names = []
            enemy_types = []

            print(f"\n  Running: {team['name']} ...", end="", flush=True)

            for i in range(num_runs):
                s1, s2, s3, s4 = team["factory"]()
                slots = [s1, s2, s3, s4]
                resultTeam = []      # the 4 slots + memosprites that startSimulator attached on its own

                resultEnemies = []
                log_first_battle = BATTLE_SHEET and i == 0     # only the first battle of each team is logged
                battle_log = _battle_log_path(team_index, team["name"]) if log_first_battle else None
                result = startSimulator(
                    cycleLimit=cycles,
                    s1=s1, s2=s2, s3=s3, s4=s4,
                    outputLog=log_first_battle,
                    enemyModule=enemy_module,
                    resultEnemies=resultEnemies,
                    logPath=battle_log,
                    **({"resultTeam": resultTeam} if _SIM_HAS_RESULT_TEAM else {}),
                )
                if log_first_battle:
                    battle_entries.append((team_index, team["name"], battle_log))

                # Collect char names on first run (after the run: it may have attached memosprites)
                chars = resultTeam if resultTeam else slots
                if i == 0:
                    char_names = [c.name for c in chars]
                    for n in char_names:
                        char_dpavs[n] = []
                        char_dmg_dcts[n] = []

                team_dpav = _parse_dpav(result)
                team_dpavs.append(team_dpav)

                for char in chars:
                    _, total_dmg = char.getTotalDMG()
                    char_dpavs[char.name].append(total_dmg / av_limit)
                    # dmgDct is per-instance state on Character; snapshot a copy since
                    # this character instance gets discarded after each run.
                    char_dmg_dcts[char.name].append(dict(char.dmgDct))

                if FINITE_ENEMY_HP and resultEnemies:
                    if i == 0:
                        enemy_names = [e.name for e in resultEnemies]
                        enemy_types = [e.enemyType.name for e in resultEnemies]
                    enemy_overkills.append([e.overkillDMG for e in resultEnemies])

                if (i + 1) % 20 == 0:
                    print(".", end="", flush=True)

            print(" done")

            avg_team = sum(team_dpavs) / num_runs
            min_team = min(team_dpavs)
            max_team = max(team_dpavs)
            moe_pct  = _95_margin_of_error_pct(team_dpavs, avg_team)

            # ── Top-3 AtkType damage distribution per character ────────────────
            char_top_types = {}  # char_name -> list[(AtkType, avg_dmg, pct_of_char_total)]
            for name in char_names:
                dcts = char_dmg_dcts[name]
                atk_types = dcts[0].keys() if dcts else []
                avg_by_type = {
                    t: sum(d.get(t, 0.0) for d in dcts) / num_runs
                    for t in atk_types
                }
                char_avg_total = sum(avg_by_type.values())
                ranked_types = sorted(avg_by_type.items(), key=lambda kv: kv[1], reverse=True)[:3]
                char_top_types[name] = [
                    (t, v, (v / char_avg_total * 100 if char_avg_total > 0 else 0.0))
                    for t, v in ranked_types
                ]

            # ── Overkill averages ────────────────────────────────────────────
            avg_overkill_per_enemy = []
            avg_overkill_total = 0.0
            if enemy_overkills:
                num_enemies = len(enemy_overkills[0])
                avg_overkill_per_enemy = [
                    sum(run[e] for run in enemy_overkills) / num_runs for e in range(num_enemies)
                ]
                avg_overkill_total = sum(avg_overkill_per_enemy)

            all_results.append({
                "name":                team["name"],
                "avg":                 avg_team,
                "min":                 min_team,
                "max":                 max_team,
                "moe_pct":             moe_pct,
                "char_names":          char_names,
                "char_dpavs":          char_dpavs,
                "char_top_types":      char_top_types,
                "enemy_names":         enemy_names,
                "enemy_types":         enemy_types,
                "avg_overkill_per_enemy": avg_overkill_per_enemy,
                "avg_overkill_total":  avg_overkill_total,
            })

        # ── Print / log summary ─────────────────────────────────────────────
        # NOTE: results are reported in the same order teams were defined in
        # TEAMS, not sorted by DPAV.
        tee.log(f"\n{separator}\n  RESULTS  ({num_runs} runs, {cycles} cycles)\n{separator}")

        for r in all_results:
            lines = [f"\n  {r['name']}"]
            lines.append(
                f"  Team DPAV  avg: {r['avg']:.3f}  |  min: {r['min']:.3f}  |  max: {r['max']:.3f}  "
                f"|  95% CI margin of error: +/-{r['moe_pct']:.2f}%"
            )
            for name in r["char_names"]:
                dpavs = r["char_dpavs"][name]
                avg_c = sum(dpavs) / num_runs
                pct   = avg_c / r["avg"] * 100 if r["avg"] > 0 else 0
                lines.append(f"    {name:<20} avg DPAV: {avg_c:.3f}  ({pct:.1f}%)")

                top_types = r["char_top_types"].get(name, [])
                for atk_type, avg_val, type_pct in top_types:
                    lines.append(f"      - {atk_type.name:<10} avg DMG: {avg_val:.3f}  ({type_pct:.1f}% of {name}'s DMG)")

            if FINITE_ENEMY_HP and r["avg_overkill_per_enemy"]:
                lines.append(f"  Avg Total Overkill DMG: {r['avg_overkill_total']:.1f}")
                for idx, avg_ok in enumerate(r["avg_overkill_per_enemy"]):
                    eName = r["enemy_names"][idx] if idx < len(r["enemy_names"]) else f"Enemy {idx}"
                    eType = r["enemy_types"][idx] if idx < len(r["enemy_types"]) else "?"
                    lines.append(f"    {eName} ({eType})  avg Overkill: {avg_ok:.1f}")
            elif not FINITE_ENEMY_HP:
                lines.append("  FINITE HP MODE: OFF (overkill not tracked)")

            # Plain DPAV numbers only, one per line in char order, so each
            # value pastes into its own row (rather than across a row).
            dpav_only = "\n".join(
                f"{sum(r['char_dpavs'][name]) / num_runs:.3f}" for name in r["char_names"]
            )
            lines.append("  DPAV only (select the lines below):")
            lines.append(dpav_only)

            tee.log("\n".join(lines))

        # ── Google Sheet export ─────────────────────────────────────────────
        xlsx_path = export_sheet_xlsx(all_results)
        tee.log(f"\n  Sheet-layout export written to: {xlsx_path}")
        print(f"Sheet-layout export written to: {xlsx_path}")

        # ── Battle sheets (first battle of every team -> one tab per team) ──
        if BATTLE_SHEET:
            _build_battle_sheets(battle_entries, tee)
            sheets_done = True

        # ── Order (as defined, NOT sorted by DPAV) ──────────────────────────
        tee.log(f"\n{separator}\n  TEAM ORDER (as defined)\n{separator}")
        for i, r in enumerate(all_results, 1):
            tee.log(f"  #{i}  {r['avg']:.3f}  —  {r['name']}")

        tee.log(f"\n{separator}\n")
    except Exception:
        import traceback
        tee.log("\n!!! ERROR during run_multi — partial results above (if any) are still valid !!!")
        tee.log(traceback.format_exc())
        raise
    finally:
        # an interrupted run still turns the teams that finished into sheets
        if BATTLE_SHEET and battle_entries and not sheets_done:
            _build_battle_sheets(battle_entries, tee)
        tee.close()

    print(f"\nLog written to {tee.filename}")


# ============================================================
# ── ENTRY POINT ─────────────────────────────────────────────
# ============================================================

if __name__ == "__main__":
    if MODE == "SINGLE":
        run_single(TEAMS, CYCLES, ENEMY_MODULE, OUTPUT_LOG)
    elif MODE == "MULTI":
        run_multi(TEAMS, NUM_RUNS, CYCLES, ENEMY_MODULE)
    else:
        raise ValueError(f"Unknown MODE: '{MODE}'. Use 'SINGLE' or 'MULTI'.")