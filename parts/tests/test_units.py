

def test_rds_on_not_taken_from_drive_voltage():
    """Digi-Key lists 'Drive Voltage (Max Rds On, Min Rds On)' before 'Rds On (Max) @ Id, Vgs'."""
    from partsel.categories import CATEGORIES
    from partsel.vendors import Product
    p = Product(vendor="digikey", mpn="X", manufacturer="M", params={
        "Drive Voltage (Max Rds On, Min Rds On)": "10V", "Rds On (Max) @ Id, Vgs": "60mOhm @ 15.9A, 10V"})
    assert CATEGORIES["mosfet"]["rds_ohm"](p) == 0.06


def test_pattern_order_wins_over_vendor_order():
    """Relay: 'Contact Rating (Current)' is listed before 'Switching Voltage'; thermistor: Digi-Key says 'R @ 25°C'."""
    from partsel.categories import CATEGORIES
    from partsel.vendors import Product
    relay = Product(vendor="digikey", mpn="K", manufacturer="M", params={
        "Contact Rating (Current)": "16 A", "Switching Voltage": "277VAC, 24VDC - Max"})
    ntc = Product(vendor="digikey", mpn="N", manufacturer="M", params={"R @ 25°C": "2.5 Ohms"})
    assert CATEGORIES["relay"]["contact_Vac"](relay) == 277
    assert CATEGORIES["ntc"]["r25_ohm"](ntc) == 2.5


def test_power_in_capital_mw_is_milliwatts():
    from partsel import units as U
    assert U.first("500MW", "W") == 0.5
    assert U.first("500 mW", "W") == 0.5
    assert U.first("2.2 MOhms", "ohm") == 2.2e6


def test_sizes_from_catalogue_text():
    from partsel import units as U
    assert U.dims('0.177" Dia x 0.472" L (4.50mm x 12.00mm)') == {"Dia": 4.5, "L": 12.0}
    assert U.dims('0.709" L x 0.197" W (18.00mm x 5.00mm)') == {"L": 18.0, "W": 5.0}
    assert U.first("35 ns", "s") == 35e-9


def test_fuse_melting_i2t_and_speed():
    """Digi-Key gives melting I²t as a bare number in A²s, and the speed as 'Slow Blow' / 'Fast Blow'."""
    from partsel.categories import CATEGORIES
    from partsel.vendors import Product
    f = CATEGORIES["fuse"]
    slow = Product(vendor="digikey", mpn="S", manufacturer="M", params={
        "Current Rating (Amps)": "16 A", "Voltage Rating - AC": "400 V", "Melting I²t": "1400.0", "Response Time": "Slow Blow"})
    fast = Product(vendor="digikey", mpn="F", manufacturer="M", params={"Melting I²t": "51.0", "Response Time": "Fast Blow"})
    assert f["i2t_A2s"](slow) == 1400 and f["speed"](slow) == "slow"
    assert f["i2t_A2s"](fast) == 51 and f["speed"](fast) == "fast"


def test_fuse_search_skips_voltage_classes_below_the_mains():
    """No 16 A fuse is catalogued at 277 V: search the 300, 400 and 500 V classes, never 250 V."""
    from partsel.categories import keywords
    kws = keywords({"category": "fuse", "require": {"current_A": {"min": 16}, "voltage_Vac": {"min": 277}}})
    assert kws == ["fuse 16A 300VAC", "fuse 16A 400VAC", "fuse 16A 500VAC"]
