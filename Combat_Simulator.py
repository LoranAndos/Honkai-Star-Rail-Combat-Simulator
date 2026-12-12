import logging
import os

import Enemy
from BuildLog import logBuildSnapshot
from Characters.Abundance.HuoHuo import HuoHuo
from Characters.Abundance.Lingsha import Lingsha
from Characters.Preservation.DanHengPermansorTerrae import DangHengPermansorTerrae
from Characters.Destruction.Saber import Saber
from Characters.Destruction.Gilgamesh import Gilgamesh
from Characters.Destruction.Ellen import Ellen
from Characters.Elation.Yao_Guang import YaoGuang
from Characters.Elation.ElationMC import ElationMC
from Characters.Elation.Evanescia import Evanescia
from Characters.Elation.Pearl import Pearl
from Characters.Elation.Sparxie import Sparxie
from Characters.Elation.SilverWolf999 import SilverWolf999
from Characters.Elation.AventurineWaveflair import AventurineWaveflair
from Characters.Elation.AeonAha import AeonAha
from Characters.Harmony.RuanMei import RuanMei
from Characters.Harmony.Sunday import Sunday
from Characters.Hunt.Archer import Archer
from Characters.Hunt.Ashveil import Ashveil
from Characters.Erudition.RinTohsaka import RinTohsaka
from Characters.Harmony.Sparkle import Sparkle
from Characters.Harmony.Tribbie import Tribbie
from Characters.Harmony.Robin import Robin
from Characters.Harmony.AstraYao import AstraYao
from Characters.Nihility.Cipher import Cipher
from Characters.Nihility.MortenaxBlade import MortenaxBlade
from Characters.Nihility.Welt import Welt
from Characters.Remembrance.RobinSummeretto import RobinSummeretto
from Memosprites.SummerSongbirds import SummerSongbirds
from MainFunctions import *
from Enemy import *
from Enemy import FINITE_ENEMY_HP, KILL_ENERGY

cycles = 5  # comment out this line if running the simulator from an external script
log = True
manual = False

EnemyElement = Element.ICE
FiveEnemyModule = EnemyModule(5, [95, 95, 95, 95, 95], [EnemyType.ADD, EnemyType.ELITE, EnemyType.BOSS, EnemyType.ADD, EnemyType.ADD], [110, 130, 158.4, 110, 110], [20, 100, 160, 20, 20], atkRatio, [EnemyElement], [1]) # 5 enemyModule
ThreeEnemyModule = EnemyModule(3, [95, 95, 95], [EnemyType.ELITE, EnemyType.BOSS, EnemyType.ELITE], [130, 158.4, 130], [100, 160, 100], atkRatio, [EnemyElement], [1]) # 3 enemyModule
TwoEnemyModule = EnemyModule(2, [95, 95], [EnemyType.ELITE, EnemyType.BOSS], [130, 158.4], [100, 160], atkRatio, [EnemyElement], [1]) # 2 enemyModule

_RUN_LOG_FLAG = "_isSimRunLog"

# The module-level logging.critical()/warning()/... calls install a console handler on the root logger the
# moment the root logger has no handler at all (an implicit logging.basicConfig()), even while logging is
# disabled. Without this, the first silent run would leave such a handler behind and every later logged run
# would also print its whole log to the console. A NullHandler keeps the root logger "configured".
if not any(isinstance(h, logging.NullHandler) for h in logging.getLogger().handlers):
    logging.getLogger().addHandler(logging.NullHandler())


def _closeRunLog() -> None:
    """Detach and close the per-run log file handler (if any)."""
    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, _RUN_LOG_FLAG, False):
            root.removeHandler(handler)
            handler.close()


def _openRunLog(path: str, level: int) -> None:
    """Start writing the log of this run to `path`.

    logging.basicConfig() only works the first time it is called in a process, and a previous
    logging.disable(CRITICAL) (every outputLog=False run does that) silences everything until it
    is undone. That made the log of every team after the first one end up in the wrong file or
    nowhere at all, so each run now gets its own file handler and logging is re-enabled first.
    """
    _closeRunLog()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    logging.disable(logging.NOTSET)
    handler = logging.FileHandler(path, mode="w", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    setattr(handler, _RUN_LOG_FLAG, True)
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(level)

AUTO_MEMOSPRITES = {"RobinSummeretto": SummerSongbirds}


def attachMemosprites(playerTeam: list) -> list:
    for master in [c for c in playerTeam if c.name in AUTO_MEMOSPRITES]:
        spriteClass = AUTO_MEMOSPRITES[master.name]
        if any(c.name == spriteClass.name for c in playerTeam):  # already passed in through extraChars
            continue
        usedRoles = {c.role for c in playerTeam}
        role = next(r for r in (Role.MEMO1, Role.MEMO2, Role.MEMO3, Role.MEMO4) if r not in usedRoles)
        playerTeam.append(spriteClass(len(playerTeam), role, master.defaultTarget, eidolon=master.eidolon, targetPrio=Priority.DEFAULT))
    return playerTeam


# noinspection PyUnboundLocalVariable,PyUnusedLocal
def startSimulator(cycleLimit=5, s1: Character = None, s2: Character = None, s3: Character = None, s4: Character = None,
                   outputLog: bool = False, enemyModule=None, manualMode=False, resultEnemies: list = None,
                   extraChars: list = None, logPath: str = None, resultTeam: list = None) -> str:
    # resultTeam: pass an empty list to get the units that really fought back, i.e. the team INCLUDING the automatically added memosprites
    # (use it to read per-character damage, see the multi run below).
    # logPath: where to write the log when outputLog is True (default: Output/<team>_<enemies>_<cycles>.log
    # next to this file). TeamCalcs passes a unique path per team so that logs never overwrite each other.
    # =============== SETTINGS ===============
    # Enemy Settings
    numEnemies = 3
    enemyLevel = [95, 95, 95]  # make sure that the number of entries in this list is the same as "numEnemies"
    enemyTypes = [EnemyType.ELITE, EnemyType.BOSS, EnemyType.ELITE] # make sure that the number of entries in this list is the same as "numEnemies"
    enemySPD = [130 ,158.4, 130]  # make sure that the number of entries in this list is the same as "numEnemies"
    toughness = [100, 160, 100]  # make sure that the number of entries in this list is the same as "numEnemies"
    attackRatio = atkRatio  # from Misc.py
    weaknesses = [Element.QUANTUM]
    actionOrder = [1, 1, 1]  # determines how many attacks enemies will have per turn
    enemyModule = ThreeEnemyModule
    #enemyModule = EnemyModule(numEnemies, enemyLevel, enemyTypes, enemySPD, toughness, attackRatio, weaknesses, actionOrder)
    # Character Settings

    # RESET CLASS-LEVEL FLAGS
    Character._SharedPunchline_value = 0
    Character.ahaFixedPunchline = False
    Character.ahaFixedPunchlineValue = 20
    Character.ahaYaoGuangUlt = False
    Character.EMCUlt = False
    Character.PearlUlt = False
    Character.PearlE2Modifier = 1.0
    Character.ahaElaDMGBoost = 1.0
    Character.savedPunchline = 0
    Character.prePunchline = 0
    Character.totalPunchline = 0
    Character.actionId = 0

    # Simulation Settings
    totalEnemyAttacks = 0
    logLevel = logging.DEBUG
    # CRITICAL: Only prints the main action taken during each turn + ultimates
    # WARNING: Prints the above plus details on all actions recorded during the turn (FuA/Bonus attacks etc.), and all AV adjustments
    # INFO: Prints the above plus buff and debuff expiry, speed adjustments, av of all chars at the start of each turn
    # DEBUG: Prints the above plus all associated buffs and debuffs present during each turn
    # =============== END OF SETTINGS ===============

    # Logging Config

    if all([a is None for a in [s1, s2, s3, s4]]):
        slot1 = Ellen(0, Role.DPS, 1, eidolon=2, targetPrio=Priority.DEFAULT)
        slot2 = AstraYao(1, Role.SUP1, 1, eidolon=0, targetPrio=Priority.DEFAULT)
        slot3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0, targetPrio=Priority.DEFAULT)
        slot4 = HuoHuo(3, Role.SUS, 1, eidolon=0, targetPrio=Priority.DEFAULT)
    if not s1:
        playerTeam = [slot1, slot2, slot3, slot4]
    else:
        playerTeam = [s1, s2, s3, s4]
    # Memosprites are separate units: a full team (4 characters + their memosprites) needs more than 4 entries.
    # They are added automatically (see AUTO_MEMOSPRITES); extraChars is only needed for a memosprite with non-default settings.
    if extraChars:
        playerTeam = playerTeam + [c for c in extraChars if c is not None]
    attachMemosprites(playerTeam)

    if outputLog:
        if logPath is None:
            log_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Output")
            teamInfo = "".join([char.name for char in playerTeam])
            enemyInfo = f"_{enemyModule.numEnemies}Enemies_{cycleLimit}Cycles"
            logPath = os.path.join(log_folder, f"{teamInfo}{enemyInfo}.log")
        _openRunLog(logPath, logLevel)
    else:
        _closeRunLog()
        logging.disable(logging.CRITICAL)  # Disable all logging messages

    avLimit = cycleLimit * 100 + 50
    simAV = 0

    # Damage Module
    dmg = DmgTracker()

    # Skill Point Module
    startingSP = 3 + [p.relic1.name for p in playerTeam if p.relic1.setType == 4].count("Passerby of Wandering Cloud")
    ElationCount = 0
    for char in playerTeam:
        if char.path == Path.ELATION:
            ElationCount += 1
    maxSP = 5
    if inTeam(playerTeam, "Sparkle"):
        if findCharName(playerTeam, "Sparkle").eidolon >= 4:
            maxSP += 3
        elif findCharName(playerTeam, "Sparkle").eidolon < 4:
            maxSP += 2
    if inTeam(playerTeam, "SparkleOld"):
        if findCharName(playerTeam, "SparkleOld").eidolon >= 4:
            maxSP += 3
        elif findCharName(playerTeam, "SparkleOld").eidolon < 4:
            maxSP += 2
    for LightconeCharacter in playerTeam:
        if LightconeCharacter.lightcone.name == "Dazzled by a Flowery World":
            maxSP += min(ElationCount, 3)
    if inTeam(playerTeam, "Archer"):
        maxSP += 2
    if inTeam(playerTeam, "RinTohsaka"):
        maxSP += 2
    spTracker = SpTracker(startingSP, maxSP)

    # Summons
    summons = addSummons([p for p in playerTeam if p.hasSummon])

    # Print Enemy Info
    eTeam = []
    for i in range(enemyModule.numEnemies):
        adjList = []
        if (i - 1) >= 0:
            adjList.append(i - 1)
        if (i + 1) < enemyModule.numEnemies:
            adjList.append(i + 1)
        eLevel = enemyModule.enemyLevel[i]
        eType = enemyModule.enemyTypes[i]
        eSPD = enemyModule.enemySPD[i]
        eToughness = enemyModule.toughness[i]
        eAction = enemyModule.actionOrder
        eWeaknesses = enemyModule.weaknesses

        # HP values per enemy type — adjust to taste
        hpByType = {EnemyType.BOSS: 5_000_000, EnemyType.ELITE: 2_000_000, EnemyType.ADD: 500_000}
        eMaxHP = hpByType.get(eType, 1_000_000)
        # hpPerEnemy = [2_000_000, 500_000, 500_000]  # one value per enemy based on enemy position
        # eMaxHP = hpPerEnemy[i] if i < len(hpPerEnemy) else 1_000_000
        eTeam.append(Enemy(i, eLevel, eType, eSPD, eToughness, eAction, eWeaknesses, adjList,
                           CanDoDamage=True, maxHP=eMaxHP))

    # Required for Character.get_alive_enemy_count() and tickShields() which
    # reference the live team rosters via class-level state.
    Character.set_combat_context(eTeam, playerTeam)

    manualPrint(manualMode,
                "===============================================================================================================================================================")
    logging.critical("Enemy Team:")
    manualPrint(manualMode, "Enemy Team:")
    for enemy in eTeam:
        logging.critical(enemy)
        manualPrint(manualMode, enemy)

    # Print Char Info
    logging.critical("\nPlayer Team:")
    manualPrint(manualMode, "\nPlayer Team:")
    for char in playerTeam:
        logging.critical(f"{char}\n")
        manualPrint(manualMode, f"{char}\n")

    # Setup equipment and char traces
    teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = [], [], [], [], [], []
    for char in playerTeam:
        initBuffs, initDebuffs, initAdv, initDelay, initHealing, initShield = char.equip()
        teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs, enemyDebuffs,
                                                                      advList, delayList, healingList, shieldList, initBuffs, initDebuffs,
                                                                      initAdv, initDelay, initHealing, initShield)
    for s in summons:
        if hasattr(s, "refreshBaseSPD"):
            s.refreshBaseSPD()

    # Setup initial AV
    for char in playerTeam:
        initCharAV(char, teamBuffs)  # apply any pre-existing speed buffs

    # Apply initial AhaSpdBuff
    for s in summons:
        if s.name == "Aha":
            SpdList = sorted([getCharSPD(char, teamBuffs) for char in playerTeam
                              if char.path == Path.ELATION], reverse=True)
            AHASpdBuffAmount = sum(0.2 * spd * 0.5 ** i for i, spd in enumerate(SpdList))
            teamBuffs = addBuffs(teamBuffs, [Buff("AhaSpdBuff", StatTypes.SPD, AHASpdBuffAmount,
                                                  Role.AHA, [AtkType.SPECIAL], 1, 1, Role.AHA, TickDown.START)])
            initCharAV(s, teamBuffs)  # re-init Aha's AV with the buff applied

    # Setup initial currHp and Maxhp
    initCharCurrentHP_MaxHp(playerTeam, teamBuffs) # apply any pre-existing Hp buffs

    # Initialize starting Punchline for all characters
    Character.SharedPunchline = ElationCount

    # Builds + battle-start stats, read back by BattleSheet.py (only writes anything when the log is on)
    if outputLog:
        logBuildSnapshot(playerTeam, teamBuffs, cycleLimit, cycleLimit * 100 + 50, startingSP, maxSP,
                         enemyModule.numEnemies)

    logging.warning("\nInitial AV Adjustments")
    avAdjustment(playerTeam, advList)  # apply any "on battle start" advances
    advList = []  # clear advList after applying

    logging.warning("\nInitial Enemy Delays")
    delayList = delayAdjustment(eTeam, delayList, enemyDebuffs)  # apply any "on battle start" delays

    allUnits = sortUnits(playerTeam + eTeam + summons)
    setPriority(allUnits)

    # Simulator Loop
    logging.critical("\n==========COMBAT SIMULATION STARTED==========")

    while simAV < avLimit:

        unit = allUnits[0]  # Find next turn
        Character.actionId += 1   # every unit turn is a new "action"
        av = unit.currAV
        simAV += av
        turnList = []
        if simAV > avLimit:  # don't parse turn once over avLimit
            break
        logging.critical("\n<<< NEW TURN >>>")
        # Reduce AV of all chars
        for u in allUnits:
            u.standardAVred(av)
            logging.info(
                f"-   {u.name} AV: {u.currAV:.3f} ENERGY: {u.currEnergy if u.isChar() and not u.isSummon() else 0:.3f} MaxHP: {u.maxHP:.3f} CurrHp {u.currHP:.3f} ShieldHP: {u.getTotalShieldHP() if hasattr(u, 'getTotalShieldHP') else 0:.3f}" )
        logging.info("")

        # Apply any special effects
        teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleSpecialEffects(unit, playerTeam, summons, eTeam, teamBuffs,
                                                                           enemyDebuffs, advList, delayList, healingList, shieldList, "START",
                                                                           spTracker, dmg, manualMode=manualMode)

        if unit.isChar() and not unit.isSummon():
            # Check if any unit can ult
            teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleUlts(playerTeam, summons, eTeam, teamBuffs,
                                                                     enemyDebuffs, advList, delayList, healingList, shieldList, spTracker, dmg,
                                                                     manualMode=manualMode, simAV=simAV)

        # Handle unit Turns
        if not unit.isChar():  # Enemy turn
            dmg.addDebuffDMG(takeDebuffDMG(unit, playerTeam, teamBuffs, enemyDebuffs))

            numAttacks = unit.takeTurn()
            totalEnemyAttacks += numAttacks
            action = f"ACTION > [ENEMY] TotalAV: {simAV:.3f} | TurnAV: {av:.3f} | {unit.name} | {numAttacks} attacks"
            logging.critical(action)
            manualPrint(manualMode, action)

            # ── Energy and damage from enemy attacks ──────────────────────
            # addEnergy runs first — it determines who gets hit and how much
            # energy they receive. handleEnemyAttacks reuses the exact same
            # hit map so damage goes to the same characters.
            energyList, hitMap, bangerBuffs = addEnergy(playerTeam, eTeam, numAttacks, enemyModule.attackRatios,
                                                        teamBuffs)
            if bangerBuffs:
                teamBuffs = addBuffs(teamBuffs, bangerBuffs)

            # Only call useHit for characters that were actually hit
            hitCharIdxs = set(idx for idx, _ in hitMap)
            for idx in hitCharIdxs:
                char = playerTeam[idx]
                bl, dbl, al, dl, tl, hl, sl = char.useHit(unit.enemyID)
                teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(
                    playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList,
                    bl, dbl, al, dl, hl, sl)
                turnList.extend(tl)
                if dbl:
                    acheron = next((c for c in playerTeam if c.name == "Acheron"), None)
                    if acheron:
                        acheron._addSlashedDream(1)
                        knotTarget = acheron._knotTarget()
                        acheron._addKnot(knotTarget)
                        logging.debug(f"ACHERON > +1 Slashed Dream from useHit debuffs ({acheron.currEnergy}/{acheron.maxEnergy})")
            energyMsg = "    CharEnergy -"
            for i in range(len(playerTeam)):
                energyMsg += f" {playerTeam[i].name}: Hit {energyList[i]:.3f} Total: {playerTeam[i].currEnergy:.3f} |"
            logging.warning(energyMsg)

            run_stop, death_msgs, hit_debuffs = handleEnemyAttacks(unit, playerTeam, hitMap, teamBuffs, enemyDebuffs, dmg)
            enemyDebuffs.extend(hit_debuffs)
            for msg in death_msgs:
                logging.critical(msg)
                manualPrint(manualMode, msg)
            # Memosprites that were reduced to 0 HP disappear (they do not die): clear their buffs and let the memomaster react
            for mChar in playerTeam:
                if getattr(mChar, "pendingDisappear", False):
                    msg = f"MEMO   > {mChar.name} was reduced to 0 HP and disappeared"
                    logging.critical(msg)
                    manualPrint(manualMode, msg)
                    bl, dbl, al, dl, tl, hl, sl = mChar.disappear()
                    mChar.shields = []
                    # only Mem's own temporary buffs (those that tick on Mem's own turns) vanish with it: its permanent stat buffs
                    # (traces / gear) and buffs from team-wide effects such as fields keep applying when it is resummoned
                    teamBuffs = [b for b in teamBuffs if b.name not in mChar.removeOnDisappear
                                 and not (b.target == mChar.role and b.tdType != TickDown.PERM and b.tickDown == mChar.role)]
                    teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(
                        playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList,
                        bl, dbl, al, dl, hl, sl)
                    turnList.extend(tl)
            if run_stop:
                break
        elif unit.isChar() and not unit.isSummon():  # Character Turn
            if manualMode:
                moveType, target = manualModule(spTracker, playerTeam, summons, eTeam, simAV, unit, "TURN")
            else:
                moveType, target = unit.takeTurn(), unit.defaultTarget
            action = f"ACTION > [CHAR] TotalAV: {simAV:.3f} | TurnAV: {av:.3f} | {unit.name} | {moveType}-move"
            logging.critical(action)
            manualPrint(manualMode, action)
            teamBuffs = tickBuffs(unit, teamBuffs, "START")
            tickShields(unit, "START")
            if moveType == "E":
                bl, dbl, al, dl, tl, hl, sl = unit.useSkl(target)
            elif moveType == "A":
                bl, dbl, al, dl, tl, hl, sl = unit.useBsc(target)
            elif moveType == "MEMO":
                bl, dbl, al, dl, tl, hl, sl = unit.useMemo(target)
            else:
                manualPrint(manualMode, "Invalid move type!")
                bl, dbl, al, dl, tl, hl, sl = [], [], [], [], [], [], []
            teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs, enemyDebuffs,
                                                                          advList, delayList, healingList, shieldList, bl, dbl, al, dl, hl, sl)
            turnList.extend(tl)
            if dbl:
                acheron = next((c for c in playerTeam if c.name == "Acheron"), None)
                if acheron:
                    acheron._addSlashedDream(1)
                    knotTarget = acheron._knotTarget()
                    acheron._addKnot(knotTarget)
                    logging.debug(f"ACHERON > +1 Slashed Dream from action debuffs ({acheron.currEnergy}/{acheron.maxEnergy})")

            # ── Circuit Connection: chain skill uses within the same logical turn ──
            # After each skill use, if the unit is still in circuitActive state,
            # run handleUlts (so any ready ults can fire between uses), process
            # pending turns, then call useSkl again. tickBuffs END and resetUnitAV
            # are intentionally deferred to after the full circuit completes so
            # buff durations are not consumed per-use.
            while getattr(unit, 'circuitActive', False):
                # Process pending turns from the previous skill use first
                while turnList:
                    teamBuffs, enemyDebuffs, advList, delayList, turnList, healingList, shieldList = processTurnList(
                        turnList, playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList,
                        delayList, healingList, shieldList, spTracker, dmg, manualMode=manualMode)
                    if turnList:
                        allUnits = sortUnits(allUnits)
                        setPriority(allUnits)
                        readySummons = [u for u in allUnits if u.isSummon() and u.currAV <= 0 and getattr(u, "breakMidTurn", True)]
                        for summon in readySummons:
                            bl, dbl, al, dl, tl, hl, sl = summon.takeTurn()
                            teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(
                                playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList, bl, dbl, al, dl, hl, sl)
                            turnList.extend(tl)
                            resetUnitAV(summon, teamBuffs, enemyDebuffs)
                        if not readySummons:
                            break

                # Energy and SP from the previous skill use
                teamBuffs = handleEnergyFromBuffs(teamBuffs, enemyDebuffs, playerTeam, eTeam)
                teamBuffs = handleSPFromBuffs(teamBuffs, spTracker)

                # Allow any ready ults to fire between circuit skill uses
                teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleUlts(
                    playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList, delayList,
                    healingList, shieldList, spTracker, dmg, manualMode=manualMode, simAV=simAV)

                # Refresh SPAmount on the unit so it sees any SP gained this cycle
                unit.SPAmount = spTracker.getCurrenSP()

                if not unit.circuitActive:
                    break  # exit condition was already triggered inside useSkl

                # Execute the next circuit skill use
                circuitAction = f"ACTION > [CIRCUIT] TotalAV: {simAV:.3f} | {unit.name} | circuit skill use {unit.circuitSklCount + 1}"
                logging.critical(circuitAction)
                manualPrint(manualMode, circuitAction)
                bl, dbl, al, dl, tl, hl, sl = unit.useSkl(target)
                teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(
                    playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList, bl, dbl, al, dl, hl, sl)
                turnList.extend(tl)
                if dbl:
                    acheron = next((c for c in playerTeam if c.name == "Acheron"), None)
                    if acheron:
                        acheron._addSlashedDream(1)
                        knotTarget = acheron._knotTarget()
                        acheron._addKnot(knotTarget)
        elif unit.isChar() and unit.isSummon():
            action = f"ACTION > [SUMMON] TotalAV: {simAV:.3f} | TurnAV: {av:.3f} | {unit.name}"
            logging.critical(action)  # Summon logic
            manualPrint(manualMode, action)
            bl, dbl, al, dl, tl, hl, sl = unit.takeTurn()
            teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs, enemyDebuffs,
                                                                          advList, delayList, healingList, shieldList, bl, dbl, al, dl, hl, sl)
            turnList.extend(tl)

        # Handle any pending attacks, yielding to summons if they become ready mid-sequence
        while turnList:
            teamBuffs, enemyDebuffs, advList, delayList, turnList, healingList, shieldList = processTurnList(turnList, playerTeam, summons, eTeam,
                                                                                    teamBuffs, enemyDebuffs, advList,
                                                                                    delayList, healingList, shieldList, spTracker, dmg,
                                                                                    manualMode=manualMode)
            if turnList:
                # A summon hit 0 AV mid-sequence — let it act before continuing
                allUnits = sortUnits(allUnits)
                setPriority(allUnits)
                readySummons = [u for u in allUnits if u.isSummon() and u.currAV <= 0 and getattr(u, "breakMidTurn", True)]
                for summon in readySummons:
                    summonAction = f"ACTION > [SUMMON] TotalAV: {simAV:.3f} | TurnAV: 0.000 | {summon.name}"
                    logging.critical(summonAction)
                    manualPrint(manualMode, summonAction)
                    bl, dbl, al, dl, tl, hl, sl = summon.takeTurn()
                    teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs, enemyDebuffs,
                                                                                  advList, delayList, healingList, shieldList, bl, dbl, al, dl, hl, sl)
                    turnList.extend(tl)
                    resetUnitAV(summon, teamBuffs, enemyDebuffs)
                    avLog = f"AV     > {summon.name} AV reset to {summon.currAV:.3f} | {summon.currSPD:.3f} SPD"
                    logging.warning(avLog)
                if not readySummons:
                    break  # should not happen, but guard against infinite loop

        # Handle any errGain from unit turns
        teamBuffs = handleEnergyFromBuffs(teamBuffs, enemyDebuffs, playerTeam, eTeam)

        # Check if any unit can ult
        teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleUlts(playerTeam, summons, eTeam, teamBuffs, enemyDebuffs,
                                                                 advList, delayList, healingList, shieldList, spTracker, dmg,
                                                                 manualMode=manualMode, simAV=simAV)

        if unit.isChar() and not unit.isSummon():
            teamBuffs = tickBuffs(unit, teamBuffs, "END")  # THIS MARKS THE END OF THE PLAYER TURN
            tickShields(unit, "END")
        elif not unit.isChar():
            enemyDebuffs = tickDebuffs(unit, enemyDebuffs)  # THIS MARKS THE END OF THE ENEMY TURN

        # Apply any special effects
        teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleSpecialEffects(unit, playerTeam, summons, eTeam, teamBuffs,
                                                                           enemyDebuffs, advList, delayList, healingList, shieldList, "END",
                                                                           spTracker, dmg, manualMode=manualMode)

        # Check if any unit can ult
        teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleUlts(playerTeam, summons, eTeam, teamBuffs, enemyDebuffs,
                                                                 advList, delayList, healingList, shieldList, spTracker, dmg,
                                                                 manualMode=manualMode, simAV=simAV)

        # Apply any speed adjustments
        spdAdjustment(playerTeam + summons, teamBuffs)
        enemySPDAdjustment(eTeam, enemyDebuffs)


        # Reset the AV of the current unit by checking its current speed
        if not unit.isSummon():
            resetUnitAV(unit, teamBuffs, enemyDebuffs)
            avLog = f"AV     > {unit.name} AV reset to {unit.currAV:.3f} | {unit.currSPD:.3f} SPD"
            logging.warning(avLog)
            manualPrint(manualMode, avLog)

        allUnits = sortUnits(allUnits)
        # Reset priorities
        setPriority(allUnits)

        # Apply any enemy delays
        delayList = delayAdjustment(eTeam, delayList, enemyDebuffs)

        # Apply any character/summon AV adjustments
        avAdjustment(playerTeam + summons, advList)
        advList = []

        # Reset Healing List (healing is consumed per-turn, so reset each AV tick)
        healingList = []
        # shieldList is NOT reset here — it is a live snapshot of character.shields,
        # which persists across turns. Shields expire via tickShields, not by clearing this list.

        if unit.isChar() and unit.isSummon():
            resetUnitAV(unit, [], [])
            avLog = f"AV     > {unit.name} AV reset to {unit.currAV:.3f} | {unit.currSPD:.3f} SPD"
            logging.warning(avLog)
            manualPrint(manualMode, avLog)

        allUnits = sortUnits(allUnits)

    logging.critical("\n==========COMBAT SIMULATION ENDED==========")

    # Extra calculations
    for char in playerTeam:
        if char.name == "Yunli":
            char.hitMultiplier = char.ults / totalEnemyAttacks

    logging.critical("\n==========SIMULATION RESULTS==========")

    # Print damage info
    debuffDMG, charDMG = 0, 0
    dmgList = []
    for enemy in eTeam:
        debuffDMG += enemy.debuffDMG
    for char in playerTeam:
        res, currCharDMG = char.getTotalDMG()
        dmgList.append(currCharDMG)
        charDMG += currCharDMG
    dpavList = [i / avLimit for i in dmgList]
    percentList = [i / dmg.getTotalDMG() * 100 for i in dmgList]

    logging.critical(f"TOTAL TEAM DMG: {dmg.getTotalDMG():.3f} | AV: {avLimit}")
    logging.critical(f"TEAM DPAV: {dmg.getTotalDMG() / avLimit:.3f}")
    logging.critical(f"TOTAL TEAM HPGAIN: {dmg.getTotalHPGain():.3f} | TOTAL TEAM HPLOSS {dmg.getTotalHPLoss():.3f}")
    if hasattr(dmg, 'getShieldGranted'):
        logging.critical(f"TOTAL SHIELD GRANTED: {dmg.getShieldGranted():.3f} | TOTAL SHIELD ABSORBED: {dmg.getShieldAbsorbed():.3f}")
        for char in playerTeam:
            logging.critical(f"  {char.name} Current Shield HP: {char.getTotalShieldHP():.1f}")
    logging.critical(
        f"DEBUFF DMG: {dmg.getDebuffDMG():.3f} | CHAR DMG: {dmg.getActionDMG():.3f} | WB DMG: {dmg.getWeaknessBreakDMG():.3f} |ELATION DMG: {dmg.getElationDMG():.3f}")
    logging.critical(
        f"SP GAINED: {spTracker.getSPGain()} | SP USED: {spTracker.getSPUsed()} | Enemy Attacks: {totalEnemyAttacks}")

    # ── Overkill summary ──────────────────────────────────────────────────────
    if FINITE_ENEMY_HP:
        totalOverkill = sum(e.overkillDMG for e in eTeam)
        logging.critical(f"FINITE HP MODE: ON | Total Overkill DMG: {totalOverkill:.1f}")
        for e in eTeam:
            logging.critical(
                f"  {e.name} ({e.enemyType.name}) | Overkill: {e.overkillDMG:.1f} | HP: {e.currHP:.0f}/{e.maxHP:.0f}")
    else:
        logging.critical("FINITE HP MODE: OFF (enemies have infinite HP)")
    res = ""
    i = 0
    for char in playerTeam:
        res += f"\n{char.name} DPAV: {dpavList[i]:.3f}, {percentList[i]:.3f}%"
        i += 1

    logging.critical(f"{res}\n")

    for char in playerTeam:
        res, charDMG = char.getTotalDMG()
        logging.critical(
            f"{char.name} > Total DMG: {charDMG:.3f} | Basics: {char.basics} | Skills: {char.skills} | Ults: {char.ults} | FuAs: {char.fuas} | MemoAttacks: {char.MemoAttack} | ElationSkills: {char.ElationSkills} | JointAttacks: {char.JointAttacks} | Leftover AV: {char.currAV:.3f} | Excess Energy: {char.currEnergy:.3f}")
        logging.critical(res)

    if resultEnemies is not None:
        resultEnemies.extend(eTeam)
    if resultTeam is not None:
        resultTeam.extend(playerTeam)

    _closeRunLog()  # flush + release the per-run log file

    return f"DPAV: {dmg.getTotalDMG() / avLimit:.3f} | SP Used: {spTracker.getSPUsed()}, SP Gain: {spTracker.getSPGain()}"


if __name__ == "__main__":
    import cProfile
    import pstats
    import io
    import os

    # =============== TOGGLE ===============
    multiRun = True  # Set to True for multiple runs, False for single run
    numRuns = 100    # Number of runs (only used when multiRun = True)
    # =============== END TOGGLE ===============

    # Enemy setup — shared between single and multi run

    enemyModule = ThreeEnemyModule

    #enemyModule = EnemyModule(5, [95, 95, 95, 95, 95], [EnemyType.ADD, EnemyType.ELITE, EnemyType.BOSS, EnemyType.ADD, EnemyType.ADD], [110, 130, 158.4, 110, 110], [20, 100, 160, 20, 20], atkRatio, [Element.PHYSICAL], [1]) # 5 enemyModule
    #enemyModule = EnemyModule(3, [95, 95, 95], [EnemyType.ELITE, EnemyType.BOSS, EnemyType.ELITE], [130, 158.4, 130], [100, 160, 100], atkRatio, [Element.FIRE], [1]) # 3 enemyModule

    # For checking which functions in the sim get called the most and how much time it takes for those calls.
    #pr = cProfile.Profile()
    #pr.enable()

    #print(startSimulator(cycleLimit=cycles, outputLog=False, enemyModule=fiveEnemies))

    #pr.disable()
    #s = io.StringIO()
    #ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
    #ps.print_stats(20)  # top 20 slowest functions
    #print(s.getvalue())

    if not multiRun:
        # Single run
        print(startSimulator(cycleLimit=cycles, outputLog=log, manualMode=manual, enemyModule=enemyModule))
    else:
        # Multiple runs
        os.makedirs("Output", exist_ok=True)

        # Build filename matching log format. So basically change both characters here and next instance, but only
        # next instance of characters matters for the result.
        slot1 = Ellen(0, Role.DPS, 1, eidolon=6, targetPrio=Priority.DEFAULT)
        slot2 = AstraYao(1, Role.SUP1, 1, eidolon=0, targetPrio=Priority.DEFAULT)
        slot3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0, targetPrio=Priority.DEFAULT)
        slot4 = HuoHuo(3, Role.SUS, 1, eidolon=0, targetPrio=Priority.DEFAULT)
        teamInfo = "".join([slot1.name, slot2.name, slot3.name, slot4.name])
        enemyInfo = f"_{enemyModule.numEnemies}Enemies_{cycles}Cycles"
        outputFile = f"Output/{teamInfo}{enemyInfo}_{numRuns}Runs.txt"

        teamDPAVList = []
        charDPAVDict = {}


        avLimit = cycles * 100 + 50

        with open(outputFile, "w") as f:
            f.write(f"Simulation Results - {numRuns} runs\n")
            f.write("=" * 80 + "\n\n")

            for i in range(numRuns):
                slot1 = Ellen(0, Role.DPS, 1, eidolon=6, targetPrio=Priority.DEFAULT)
                slot2 = AstraYao(1, Role.SUP1, 1, eidolon=0, targetPrio=Priority.DEFAULT)
                slot3 = RobinSummeretto(2, Role.SUP2, 1, eidolon=0, targetPrio=Priority.DEFAULT)
                slot4 = HuoHuo(3, Role.SUS, 1, eidolon=0, targetPrio=Priority.DEFAULT)
                resultTeam = []
                result = startSimulator(
                    cycleLimit=cycles,
                    s1=slot1, s2=slot2, s3=slot3, s4=slot4,
                    outputLog=False,
                    enemyModule=enemyModule,
                    resultTeam=resultTeam
                )

                # Parse team DPAV from result string
                dpav = float(result.split("DPAV: ")[1].split(" |")[0])
                teamDPAVList.append(dpav)

                # Get per-character DPAV
                team = resultTeam
                k = 0
                runLine = f"Run {i+1:>4}: Team DPAV: {dpav:.3f}"
                for char in team:
                    _, charTotalDMG = char.getTotalDMG()

                    charDPAV = charTotalDMG / avLimit

                    if char.name not in charDPAVDict:
                        charDPAVDict[char.name] = []

                    charDPAVDict[char.name].append(charDPAV)

                    runLine += f" | {char.name}: {charDPAV:.3f}"

                f.write(runLine + "\n")

                if (i + 1) % 10 == 0:
                    print(f"Completed {i+1}/{numRuns} runs...")

            # Write averages
            avgTeamDPAV = sum(teamDPAVList) / numRuns
            f.write("\n" + "=" * 80 + "\n")
            f.write("AVERAGES\n")
            f.write("=" * 80 + "\n")
            f.write(f"Average Team DPAV: {avgTeamDPAV:.3f}\n")
            for charName, dpavList in charDPAVDict.items():
                avgCharDPAV = sum(dpavList) / numRuns
                f.write(f"Average {charName} DPAV: {avgCharDPAV:.3f} Percentage: {(avgCharDPAV/avgTeamDPAV)*100:.3f}%\n")
            f.write("\n")
            f.write(f"Min Team DPAV: {min(teamDPAVList):.3f}\n")
            f.write(f"Max Team DPAV: {max(teamDPAVList):.3f}\n")

        print(f"\nDone! Results written to {outputFile}")
        print(f"Average Team DPAV: {avgTeamDPAV:.3f}")