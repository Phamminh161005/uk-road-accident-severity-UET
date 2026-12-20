"""Variables offered in the descriptive dashboard, in display order."""

ROAD = {
    "Giới hạn tốc độ (mph)": "speed_limit",
    "Khu vực": "urban_or_rural_area",
    "Ánh sáng": "light_conditions",
    "Loại đường": "road_type",
    "Hạng đường": "first_road_class",
    "Loại giao lộ": "junction_detail",
    "Điều khiển giao lộ": "junction_control",
    "Thời tiết": "weather_conditions",
    "Tình trạng mặt đường": "road_surface_conditions",
    "Số phương tiện": "vehicles_band",
    "Tuổi người điều khiển trẻ nhất": "min_driver_age_band",
    "Xe máy trong vụ": "has_motorcycle",
    "Xe đạp trong vụ": "has_pedal_cycle",
    "Ô tô trong vụ": "has_car",
    "Xe buýt hoặc xe khách trong vụ": "has_bus_coach",
    "Xe tải trên 3,5 tấn trong vụ": "has_heavy_goods",
    "Xe tải nhẹ hoặc xe van trong vụ": "has_light_goods",
    "Phương tiện cá nhân có động cơ trong vụ": "has_escooter",
    "Người điều khiển 17–24 tuổi": "has_young_driver",
    "Người điều khiển từ 70 tuổi": "has_older_driver",
    "Người đi bộ thương vong": "has_pedestrian_casualty",
    "Người đi xe đạp thương vong": "has_cyclist_casualty",
    "Người đi xe máy thương vong": "has_motorcyclist_casualty",
    "Trẻ em từ 15 tuổi trở xuống thương vong": "has_child_casualty",
    "Người từ 70 tuổi thương vong": "has_older_casualty",
}
PEOPLE = {
    "Nhóm tuổi": "age_band_of_casualty",
    "Vai trò trong vụ": "casualty_class",
    "Hình thức tham gia giao thông": "casualty_type",
    "Phương tiện liên quan": "casualty_vehicle_group",
    "Giới tính": "sex_of_casualty",
}
DRIVER_AGES = ["≤16", "17–24", "25–34", "35–44", "45–54", "55–64", "65–74", "75+"]
VEHICLE_COUNTS = ["1 xe", "2 xe", "3 xe", "4+ xe"]
