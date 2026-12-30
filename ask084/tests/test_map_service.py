import pytest
from app.services.map_service import get_distance, MapServiceError


def test_same_point_is_zero():
    assert get_distance(24.8886, 102.8606, 24.8886, 102.8606) == 0


def test_distance_is_symmetric():
    a = get_distance(24.8886, 102.8606, 25.1019, 102.9292)
    b = get_distance(25.1019, 102.9292, 24.8886, 102.8606)
    assert a == b


def test_one_degree_latitude_is_about_111km():
    assert 110.5 < get_distance(25.0, 102.0, 26.0, 102.0) < 111.8


def test_south_station_to_airport_is_plausible():
    # about 24-25 km in a straight line
    assert 23 < get_distance(24.8886, 102.8606, 25.1019, 102.9292) < 26


def test_rejects_latitude_out_of_range():
    with pytest.raises(MapServiceError):
        get_distance(95, 102.0, 25.0, 102.0)


def test_rejects_non_numbers():
    with pytest.raises(MapServiceError):
        get_distance("abc", 102.0, 25.0, 102.0)
    with pytest.raises(MapServiceError):
        get_distance(None, 102.0, 25.0, 102.0)
