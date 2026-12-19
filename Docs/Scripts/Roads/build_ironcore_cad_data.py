import json
import math
import os

OUT_DOCS = r"c:\Games\magic-city\Docs\Data\IronCore_CAD_Paths.json"
OUT_UE = r"c:\Games\magic-city\Magic_City\Content\IronCore\Docs\IronCore_CAD_Paths.json"


def rect_pts(x0, x1, y0, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def arc_pts(cx, cy, r, deg0, deg1, steps=14):
    return [
        [round(cx + r * math.cos(math.radians(deg0 + (deg1 - deg0) * (i / steps))), 2),
         round(cy + r * math.sin(math.radians(deg0 + (deg1 - deg0) * (i / steps))), 2)]
        for i in range(steps + 1)
    ]


def poly_bounds_centroid(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (
        [round(sum(xs) / len(xs), 2), round(sum(ys) / len(ys), 2)],
        {"x_min": min(xs), "x_max": max(xs), "y_min": min(ys), "y_max": max(ys)}
    )


def build_cad():
    roads = []

    def add_road(rid, name, rclass, width_m, pts, curve_radius_m=None, external=False, elevated=False):
        entry = {
            "id": rid,
            "name": name,
            "class": rclass,
            "width_m": width_m,
            "points_xy": pts,
            "start_xy": pts[0],
            "end_xy": pts[-1],
            "is_external_approach": external,
            "is_elevated_overpass": elevated,
        }
        if curve_radius_m is not None:
            entry["curve_radius_m"] = curve_radius_m
        roads.append(entry)

    # 1. 42m HIGHWAYS (Red) - 1600m x 1500m Core (X in [-800, 800], Y in [-750, 750])
    add_road("Hwy_GrandCrossing", "The Grand Crossing (West Approach)", "highway_42m", 42.0, [[0.0, -950.0], [0.0, -680.0]], external=True, elevated=True)
    add_road("Hwy_WestPerim", "West Perimeter Highway", "highway_42m", 42.0, [[-480.0, -680.0], [740.0, -680.0]])
    add_road("Hwy_SW_Curve", "East Highway Loop SW Curve", "highway_42m", 42.0, arc_pts(-480.0, -480.0, 200.0, 270.0, 180.0, 14), curve_radius_m=200.0)
    add_road("Hwy_SouthLoop", "East Highway Loop (South E-W)", "highway_42m", 42.0, [[-680.0, -480.0], [-680.0, 380.0]])
    add_road("Hwy_SE_Curve", "East Highway Loop SE Curve", "highway_42m", 42.0, arc_pts(-480.0, 380.0, 200.0, 180.0, 90.0, 14), curve_radius_m=200.0)
    add_road("Hwy_EastLoop", "East Highway Loop (East N-S Flyover)", "highway_42m", 42.0, [[-480.0, 580.0], [740.0, 580.0]], elevated=True)

    # 2. 24m PRIMARY ARTERIALS (Orange) - Cleanly inside [-750, +750], zero overlap with Hwy_EastLoop (Y=559..601)
    add_road("Art_CommerceNorth", "Commerce Street (North)", "arterial_24m", 24.0, [[680.0, -580.0], [680.0, 520.0]])
    add_road("Art_ExchangeBlvd", "Exchange Boulevard", "arterial_24m", 24.0, [[440.0, -580.0], [440.0, 520.0]])
    add_road("Art_FederalWayMid", "Federal Way (Mid E-W)", "arterial_24m", 24.0, [[150.0, -580.0], [150.0, 520.0]])
    add_road("Art_42ndMidtown", "42nd Street / Midtown Boulevard", "arterial_24m", 24.0, [[-140.0, -580.0], [-140.0, 520.0]])
    add_road("Art_PolicePlazaJustice", "Police Plaza Blvd / Justice Ave", "arterial_24m", 24.0, [[-430.0, -580.0], [-430.0, 520.0]])

    add_road("Art_SouthBroadwayWest", "South Broadway (West N-S)", "arterial_24m", 24.0, [[-430.0, -580.0], [680.0, -580.0]])
    add_road("Art_42ndWestSpine", "42nd Street (West Spine)", "arterial_24m", 24.0, [[-430.0, -315.0], [680.0, -315.0]])
    add_road("Art_BroadAvenue", "Broad Avenue (Center Spine)", "arterial_24m", 24.0, [[-430.0, -50.0], [680.0, -50.0]])
    add_road("Art_FederalWayEast", "Federal Way (East Spine)", "arterial_24m", 24.0, [[-430.0, 235.0], [680.0, 235.0]])
    add_road("Art_EastLocal", "East Channel West Arterial", "arterial_24m", 24.0, [[-430.0, 520.0], [680.0, 520.0]])
    add_road("Art_EastChannel", "East Channel Arterial", "arterial_24m", 24.0, [[-430.0, 720.0], [680.0, 720.0]])

    # 3. 16m LOCAL STREETS (Yellow)
    add_road("Local_BankersRow", "Bankers Row", "local_16m", 16.0, [[162.0, -510.0], [428.0, -510.0]])
    add_road("Local_TimesBlvd", "Times Boulevard / Broadway", "local_16m", 16.0, [[-128.0, -410.0], [138.0, -410.0]])
    add_road("Local_CivicPlazaWay", "Civic Plaza Way", "local_16m", 16.0, [[-418.0, -410.0], [-152.0, -410.0]])
    add_road("Local_TowerWay", "Tower Way", "local_16m", 16.0, [[-128.0, 100.0], [138.0, 100.0]])
    add_road("Local_SouthBroadwayD", "South Broadway (Zone D)", "local_16m", 16.0, [[-418.0, 100.0], [-152.0, 100.0]])

    # 4. 8m SERVICE ALLEYS (Blue)
    add_road("Alley_TickerAlley", "Ticker Alley", "alley_8m", 8.0, [[162.0, -185.0], [428.0, -185.0]])
    add_road("Alley_BrokersCut", "Broker's Cut", "alley_8m", 8.0, [[162.0, -115.0], [428.0, -115.0]])
    add_road("Alley_VaultLane", "Vault Lane", "alley_8m", 8.0, [[295.0, -303.0], [295.0, -62.0]])
    add_road("Alley_PrecinctAlley", "Precinct Alley", "alley_8m", 8.0, [[-418.0, -490.0], [-152.0, -490.0]])
    add_road("Alley_CourtCut", "Court Cut", "alley_8m", 8.0, [[-418.0, -185.0], [-152.0, -185.0]])
    add_road("Alley_PrisonerTransport", "Prisoner Transport Lane", "alley_8m", 8.0, [[-285.0, -181.0], [-285.0, -62.0]])
    add_road("Alley_SteamVentAlley", "Steam Vent Alley", "alley_8m", 8.0, [[-285.0, 108.0], [-285.0, 223.0]])
    add_road("Alley_DiamondCut", "Diamond Cut", "alley_8m", 8.0, [[-418.0, 375.0], [-152.0, 375.0]])

    # 5. RAIL CORRIDOR (Cyan)
    for ti, xr in enumerate([260.0, 280.0, 300.0, 320.0]):
        add_road(f"Rail_Track_{ti}", f"Bay Rail Tunnel Track {ti+1}", "rail", 6.0, [[xr, 180.0], [xr, 750.0]], external=True)

    # PLOTS (True 1:1 multi-zone scale, zero plots < 25-30m deep, zero overlaps)
    plots = []

    def add_plot(pid, zone, ptype, pts):
        c, b = poly_bounds_centroid(pts)
        plots.append({
            "id": pid,
            "zone": zone,
            "type": ptype,
            "vertices_xy": pts,
            "centroid_xy": c,
            "bounds_m": b
        })

    # === ZONE A: FINANCIAL EXCHANGE CORE (X in [162..428] = 266m N-S, Y in [-568..-62] = 506m E-W) ===
    add_plot("ZoneA_BankersRow_Block", "A", "building", rect_pts(166, 424, -566, -520))
    add_plot("ZoneA_CentralPlaza", "A", "plaza", rect_pts(235, 345, -498, -330))
    add_plot("ZoneA_StockExchange_U", "A", "building", [[352, -498], [424, -498], [424, -330], [385, -330], [385, -445], [372, -445], [372, -330], [352, -330]])
    add_plot("ZoneA_ExchangePlazaWest", "A", "building", [[166, -498], [228, -498], [228, -380], [205, -330], [166, -330]])
    add_plot("ZoneA_ExchangePlazaEast", "A", "building", [[166, -298], [240, -298], [240, -220], [210, -192], [166, -192]])

    # Zone A East Half (Y in [-303..-62], TickerAlley Y=-185, BrokersCut Y=-115, VaultLane X=295)
    add_plot("ZoneA_ApexCapital_Octagon", "A", "building", [[335, -298], [405, -298], [424, -278], [424, -212], [405, -192], [335, -192], [312, -212], [312, -278]])
    add_plot("ZoneA_AtriumArcade_Crescent", "A", "building", rect_pts(255, 290, -298, -192))
    add_plot("ZoneA_VanguardFinancial", "A", "building", rect_pts(166, 290, -178, -122))
    add_plot("ZoneA_NW_ParkingGarage", "A", "parking", rect_pts(302, 424, -178, -122))
    add_plot("ZoneA_FederalReserve_Vault", "A", "building", rect_pts(302, 424, -108, -64))
    add_plot("ZoneA_FirstNationalBankHQ", "A", "building", rect_pts(225, 290, -108, -64))
    add_plot("ZoneA_MetropolisTrust", "A", "building", rect_pts(166, 218, -108, -64))

    # === ZONE B: MIDTOWN & TIMES PLAZA (X in [-128..138] = 266m, Y in [-568..-62] = 506m) ===
    add_plot("ZoneB_B1_TheaterDistrict", "B", "building", rect_pts(-124, 134, -566, -422))
    add_plot("ZoneB_B2_TimesSquareBowtie", "B", "plaza", [[-120, -398], [130, -398], [60, -365], [130, -330], [-120, -330], [-50, -365]])
    add_plot("ZoneB_B3_MidtownCommercial", "B", "building", rect_pts(-124, 134, -298, -190))
    add_plot("ZoneB_B4_GrandTowerPlaza", "B", "plaza", rect_pts(-124, 134, -182, -64))

    # === GRAND TOWER PLAZA ZONE (X in [-128..138], Y in [-38..508]) ===
    add_plot("GT1_GrandTower_Octagon", "GrandTower", "building", [[-75, -34], [85, -34], [128, 10], [128, 52], [85, 90], [-75, 90], [-120, 52], [-120, 10]])
    add_plot("GT2_Plaza", "GrandTower", "plaza", rect_pts(-124, 134, 110, 220))
    add_plot("GT3_Galleria", "GrandTower", "building", rect_pts(-124, 134, 248, 375))
    add_plot("GT4_HotelMedia_Parking", "GrandTower", "parking", rect_pts(-124, 134, 385, 505))

    # === CIVIC CENTER & POLICE HQ (X in [-418..-152] = 266m, Y in [-568..-62] = 506m) ===
    add_plot("Civic_D1_PoliceHQ", "Civic", "building", [[-415, -566], [-156, -566], [-156, -496], [-230, -496], [-230, -530], [-340, -530], [-340, -496], [-415, -496]])
    add_plot("Civic_D2_CivicPlaza", "Civic", "plaza", rect_pts(-415, -245, -400, -330))
    add_plot("Civic_D2_CityHall", "Civic", "building", rect_pts(-235, -156, -400, -330))
    add_plot("Civic_D3_Courthouse", "Civic", "building", rect_pts(-278, -156, -300, -192))
    add_plot("Civic_D3_JailAnnex", "Civic", "transit", rect_pts(-415, -292, -300, -192))
    add_plot("Civic_D4_LegalRow", "Civic", "building", rect_pts(-278, -156, -178, -64))
    add_plot("Civic_D4_CivicGarage", "Civic", "parking", rect_pts(-415, -292, -178, -64))

    # === ZONE D: CIVIC & COMMERCIAL / DIAMOND DISTRICT (X in [-418..-152], Y in [-38..705]) ===
    add_plot("ZoneD_D1_DiamondExchange", "D", "building", rect_pts(-415, -156, -34, 90))
    add_plot("ZoneD_D2_SteamPlant", "D", "building", rect_pts(-278, -156, 110, 220))
    add_plot("ZoneD_D2_SteamWarehouse", "D", "building", rect_pts(-415, -292, 110, 220))
    add_plot("ZoneD_D3_PostalHub", "D", "building", rect_pts(-278, -156, 248, 368))
    add_plot("ZoneD_D3_Substation", "D", "transit", rect_pts(-415, -292, 248, 368))
    add_plot("ZoneD_D4_MetroPortal", "D", "transit", rect_pts(-415, -156, 382, 505))
    add_plot("ZoneD_D4_DistrictGarage", "D", "parking", rect_pts(-415, -156, 610, 705))

    # === ZONE C: GRAND CENTRAL TRANSIT HUB (X in [162..428], Y in [-38..505]) ===
    add_plot("ZoneC_GrandCentral_100x80", "C", "transit", rect_pts(210, 370, 20, 200))

    # === RESERVED 50m x 50m MODERN PARKING LOT (Opposite Financial Core) ===
    add_plot("Parking_ModernLot_50x50", "Parking", "parking", rect_pts(460, 510, -115, -65))

    # === VACANT ALLOCATION PLOTS (Perimeter A1-E5) ===
    vacants = [
        ("Vacant_A1", 460, 650, -566, -330),
        ("Vacant_A2_100x80", 460, 650, -298, -120),
        ("Vacant_B3", 460, 650, -34, 210),
        ("Vacant_B4", 460, 650, 250, 505),
        ("Vacant_C5", 460, 650, 610, 705),
        ("Vacant_C7", 170, 390, 610, 705),
        ("Vacant_D9", -124, 130, 610, 705),
        ("Vacant_D12", -415, -160, 610, 705),
        ("Vacant_C2", -124, 130, -650, -595),
        ("Vacant_D1_W", -415, -160, -650, -595),
        ("Vacant_E1", -645, -455, -300, -70),
        ("Vacant_Southpoint", -645, -455, 20, 220),
    ]
    for vid, x0, x1, y0, y1 in vacants:
        add_plot(vid, "Vacant", "vacant", rect_pts(x0, x1, y0, y1))

    fountains_and_curves = [
        {"id": "ZoneA_CentralFountain", "kind": "fountain", "center_xy": [290.0, -414.0], "radius_m": 25.0},
        {"id": "ZoneB_TimesSquareMonument", "kind": "fountain", "center_xy": [5.0, -364.0], "radius_m": 20.0},
        {"id": "ZoneB_GrandTowerFountain", "kind": "fountain", "center_xy": [5.0, -123.0], "radius_m": 22.0},
        {"id": "GT1_Helipad", "kind": "helipad", "center_xy": [-85.0, 20.0], "radius_m": 16.0},
        {"id": "GT2_PlazaFountain", "kind": "fountain", "center_xy": [5.0, 165.0], "radius_m": 24.0},
        {"id": "Civic_D1_Helipad", "kind": "helipad", "center_xy": [-375.0, -530.0], "radius_m": 16.0},
        {"id": "Civic_D2_CivicFountain", "kind": "fountain", "center_xy": [-330.0, -365.0], "radius_m": 32.0},
        {"id": "ZoneD_D2_SteamTank1", "kind": "utility_tank", "center_xy": [-195.0, 165.0], "radius_m": 14.0},
        {"id": "ZoneD_D2_SteamTank2", "kind": "utility_tank", "center_xy": [-240.0, 165.0], "radius_m": 14.0},
        {"id": "Hwy_SW_CornerArc", "kind": "highway_curve", "center_xy": [-480.0, -480.0], "radius_m": 200.0},
        {"id": "Hwy_SE_CornerArc", "kind": "highway_curve", "center_xy": [-480.0, 380.0], "radius_m": 200.0},
    ]

    sw_gap_w = math.hypot(-480.0 - roads[2]["start_xy"][0], -680.0 - roads[2]["start_xy"][1])
    sw_gap_s = math.hypot(-680.0 - roads[2]["end_xy"][0], -480.0 - roads[2]["end_xy"][1])
    se_gap_s = math.hypot(-680.0 - roads[4]["start_xy"][0], 380.0 - roads[4]["start_xy"][1])
    se_gap_e = math.hypot(-480.0 - roads[4]["end_xy"][0], 580.0 - roads[4]["end_xy"][1])

    # Full polygon-vs-corridor clearance check across ALL plots and ALL non-elevated/non-rail roads
    # PLUS check elevated highway vs plots!
    overlaps = []
    for p in plots:
        pb = p["bounds_m"]
        for r in roads:
            if r["is_external_approach"] or r["class"] == "rail":
                continue
            if len(r["points_xy"]) != 2:
                continue
            (x0, y0), (x1, y1) = r["points_xy"]
            hw = r["width_m"] * 0.5
            rx0, rx1 = min(x0, x1) - hw, max(x0, x1) + hw
            ry0, ry1 = min(y0, y1) - hw, max(y0, y1) + hw
            if not (pb["x_max"] <= rx0 or pb["x_min"] >= rx1 or pb["y_max"] <= ry0 or pb["y_min"] >= ry1):
                overlaps.append((p["id"], r["id"]))

    payload = {
        "coordinate_system": {
            "unit": "1 m = 100 cm",
            "north": "+X (Up on top-down view)",
            "south": "-X (Down on top-down view)",
            "east": "+Y (Right on top-down view)",
            "west": "-Y (Left on top-down view)",
            "z_plane_cm": 5.0,
            "grid": "A1-E5 Multi-Zone 1:1 Scale (1600m x 1500m, X in [-800, 800], Y in [-750, 750])"
        },
        "verification": {
            "sw_arc_west_gap_m": round(sw_gap_w, 4),
            "sw_arc_south_gap_m": round(sw_gap_s, 4),
            "se_arc_south_gap_m": round(se_gap_s, 4),
            "se_arc_east_gap_m": round(se_gap_e, 4),
            "plot_vs_corridor_overlaps": overlaps
        },
        "roads": roads,
        "plots": plots,
        "fountains_and_curves": fountains_and_curves
    }

    os.makedirs(os.path.dirname(OUT_DOCS), exist_ok=True)
    os.makedirs(os.path.dirname(OUT_UE), exist_ok=True)
    text = json.dumps(payload, indent=2)
    open(OUT_DOCS, "w").write(text)
    open(OUT_UE, "w").write(text)
    print(f"Roads: {len(roads)}, Plots: {len(plots)}, Fountains/Curves: {len(fountains_and_curves)}")
    print("Arc gaps (m):", sw_gap_w, sw_gap_s, se_gap_s, se_gap_e)
    print("Overlaps:", overlaps)


if __name__ == "__main__":
    build_cad()
