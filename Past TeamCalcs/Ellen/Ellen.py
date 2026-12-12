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