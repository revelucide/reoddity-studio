# desktop EP001 episode.json (sha 3510ff46...) as relayed 2026-12-16, rebuilt as data
SC1 = {"id": "SC1", "environment": "office", "transition_in": "open",
 "marks": {"sc1_start": [1.6, -2.1], "sc1_stop": [1.9, 0.05]}, "start": {"mark": "sc1_start", "heading": 172},
 "legs": [{"name": "to_desk_side", "via": [], "stop": "sc1_stop", "speed": 1.0, "mark_tolerance": 0.3, "final_facing": 250, "t_start": 1.0}],
 "viewpoints": {"office_SE_high": [2.6, -2.2, 2.2], "office_S_mid": [0.4, -2.25, 1.6], "office_S_west_high": [-0.8, -2.3, 2.0], "office_NW_high": [-2.6, 2.2, 2.1]},
 "establishing_viewpoint": "office_NW_high", "follow_viewpoint": "office_S_mid"}
SC2 = {"id": "SC2", "environment": "office", "transition_in": "time_jump", "start": {"mark": "outside_door", "heading": 90},
 "legs": [{"name": "back_to_desk", "via": [[-1.6, -1.2]], "stop": "desk_front", "speed": 1.1, "mark_tolerance": 0.3, "settle_by": "first_still_beat", "settle_margin_s": 0.3}],
 "viewpoints": {"office_SE_high": [2.6, -2.2, 2.2], "office_E_mid": [2.7, 0.3, 1.65]}, "establishing_viewpoint": "office_SE_high", "follow_viewpoint": "office_E_mid"}
SC3 = {"id": "SC3", "environment": "gym", "transition_in": "location_change", "start": {"mark": "outside_start", "heading": 0},
 "legs": [{"name": "entry", "via": ["inside_door"], "stop": "sign_mark", "speed": 1.1, "mark_tolerance": 0.3, "settle_by": "first_still_beat", "settle_margin_s": 0.3}],
 "viewpoints": {"gym_corner_SE": [3.5, -4.6, 2.5], "gym_mid_E": [3.4, 0.8, 1.9], "gym_near_sign": [2.8, -3.6, 1.7]},
 "establishing_viewpoint": "gym_corner_SE", "follow_viewpoint": "gym_mid_E", "door_point": [-1.5, 4.0, 1.0]}
import copy
# preview v4: Home Kit H1/H2 (owner 2026-12-17) split the gym scene: SC3 gym / SC4 home_living / SC5 home_bedroom / SC6 gym; old SC4-SC6 -> SC7-SC9
SC3H1 = {"id": "SC4", "environment": "home_living", "transition_in": "location_change", "marks": {"hl_spot": [0.9, -0.6], "hl_away": [-1.27, -0.6]},
 "start": {"mark": "hl_spot", "heading": 10}, "legs": [{"name": "later", "via": [], "stop": "hl_away", "speed": 1.0, "mark_tolerance": 0.3, "t_start": 8.0}],
 "viewpoints": {"hl_est": [1.6, -4.2, 2.0], "hl_follow": [0.0, -3.4, 1.5]}, "establishing_viewpoint": "hl_est", "follow_viewpoint": "hl_follow"}
SC3H2 = {"id": "SC5", "environment": "home_bedroom", "transition_in": "location_change", "marks": {"hb_bedside": [-1.2, 0.85], "hb_away": [-1.27, -1.5]},
 "start": {"mark": "hb_bedside", "heading": -5}, "legs": [{"name": "later", "via": [], "stop": "hb_away", "speed": 1.0, "mark_tolerance": 0.3, "t_start": 8.0}],
 "viewpoints": {"hb_est": [1.6, -4.2, 2.0], "hb_follow": [-0.2, -3.4, 1.5]}, "establishing_viewpoint": "hb_est", "follow_viewpoint": "hb_follow"}
SC3B = dict(copy.deepcopy(SC3), id="SC6", start={"mark": "sign_mark", "heading": 40}, legs=[{"name": "later", "via": [], "stop": [-1.5, 1.6], "speed": 1.0, "mark_tolerance": 0.3, "t_start": 10.0}])
SC4 = dict(copy.deepcopy(SC2), id="SC7")
SC5 = dict(copy.deepcopy(SC1), id="SC8", transition_in="time_jump"); SC5["viewpoints"] = {k: v for k, v in SC1["viewpoints"].items() if k != "office_NW_high"}; SC5["establishing_viewpoint"] = "office_S_west_high"
SC6 = dict(copy.deepcopy(SC2), id="SC9")
EP = {"schema": "stage6_episode/1", "episode_id": "EP001", "title": "What If Every Day Lasted 48 Hours? (Joe-only cut, no graphics)",
 "inputs": {"script": "inputs/script.txt", "narration": "inputs/48_Hour_Day_Full_Narration_v2.mp3", "corrections": "inputs/corrections.json"},
 "approvals": {"script_approved": True, "narration_real": True, "narration_source": "owner_tts"},
 "punchlines": [{"phrase": 6, "word": "screwed.", "role": "absurd beat"}, {"phrase": 17, "word": "Monday.", "role": "turn"}, {"phrase": 20, "word": "salary,", "role": "punchline"}, {"phrase": 27, "word": "meeting.", "role": "final punchline"}],
 "scenes": [SC1, SC2, SC3, SC3H1, SC3H2, SC3B, SC4, SC5, SC6],
 "render": {"preview": {"width": 540, "height": 960, "engine": "BLENDER_EEVEE", "samples": 6, "compositor": True},
            "final": {"width": 1080, "height": 1920, "engine": "BLENDER_EEVEE", "samples": 6, "compositor": True, "painterly_scale_with_resolution": True}},
 "captions": {"style": {"font": "Inter", "weight": "ExtraBold", "size_px_at_1920": 92, "primary": "#FFFFFF", "highlight": "#FFD84D", "outline": "#000000", "outline_px_at_1920": 8, "margin_bottom_frac": 0.2}, "max_words": 4, "max_chars_per_line": 18},
 "audio": {"music": False, "sfx": False, "target_lufs": -14.0}}
