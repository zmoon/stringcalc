import numpy as np
import pint
import pint.testing
import pytest

from stringcalc import frets


@pytest.mark.parametrize(
    "n, expected",
    [
        (12, 0.5),
        (24, 0.75),
        ([12, 24], np.array([0.5, 0.75], dtype=float)),
        (1, 0.05613),
        (5, 0.25085),
    ],
)
def test_d_et_rel(n, expected):
    np.testing.assert_allclose(frets.distance_et(n, L=1), expected, rtol=1e-4)


@pytest.mark.parametrize("n", [1, 5, 12, 24, 37])
def test_fret_from_distance_round_trip(n):
    d = frets.distance_et(n, L=650)
    assert frets.fret_from_distance(d, L=650) == pytest.approx(n)


def test_fret_from_distance():
    assert frets.fret_from_distance(0, L=650) == 0
    assert frets.fret_from_distance("32.5 cm", L="650 mm") == pytest.approx(12)
    assert frets.fret_from_distance(12, L='24"') == pytest.approx(12)
    assert frets.fret_from_distance(1 - 2 ** (-5.5 / 12), L=1) == pytest.approx(5.5)
    with pytest.raises(pint.DimensionalityError):
        frets.fret_from_distance("1 kg", L="650 mm")


@pytest.mark.parametrize("d", [-1, 650, 700, np.inf, np.nan])
def test_fret_from_distance_out_of_range(d):
    with pytest.raises(ValueError):
        frets.fret_from_distance(d, L=650)


def test_fret_cli():
    from typer.testing import CliRunner

    from stringcalc.cli import app

    runner = CliRunner()
    result = runner.invoke(app, ["fret", "32.5 cm", "-L", "650 mm"])
    assert result.exit_code == 0, result.output
    assert float(result.output) == pytest.approx(12)
    nearest = runner.invoke(app, ["fret", "36", "-L", "650", "--nearest"])
    assert nearest.exit_code == 0, nearest.output
    assert nearest.output.strip() == "1"
    assert runner.invoke(app, ["fret", "650", "-L", "650"]).exit_code == 2


def test_ds_et_rel():
    ret = frets.distances(N=24, L=1)
    assert ret.loc[12].d == 0.5
    assert ret.loc[24].d == 0.75


def test_ds_invalid():
    with pytest.raises(ValueError, match=r"invalid `method` 'asdf'"):
        frets.distances(N=17, L=21, method="asdf")


@pytest.mark.parametrize(
    "n",
    [
        -1,
        -0.1,
        [-2, -1],
        [-1, 0, 1],
    ],
)
def test_d_et_invalid(n):
    with pytest.raises(ValueError, match="input fret numbers should be positive"):
        frets.distance_et(n=n, L=25)


@pytest.mark.parametrize(
    "ab, d, expected",
    [
        ((0, 2), 2, 18.332),
        ((2, None), 16.3316, 18.332),
        ((2, None), 21, 23.572),
        ((0, 1), 1, 17.817),
        ((1, 0), 1, 17.817),
    ],
)
def test_l_from_d(ab, d, expected):
    assert frets.length_from_distance(ab, d) == pytest.approx(expected, abs=5e-4)


def test_l_from_d_pint():
    # Seems not to work with `pytest.approx`
    ret = frets.length_from_distance(ab=(1, 0), d="1in")
    expected = 17.817 * frets.ureg("in")
    delta = 5e-4 * frets.ureg("in")
    assert expected - delta <= ret <= expected + delta

    pint.testing.assert_allclose(
        frets.length_from_distance(ab=(1, 0), d='1"'),
        17.817 * frets.ureg("in"),
        rtol=1e-4,
    )

    other_ureg = pint.UnitRegistry()
    pint.testing.assert_allclose(
        frets.length_from_distance((0, 1), other_ureg("3 cm")).to("inch"),
        21.04388 * frets.ureg("in"),
        rtol=1e-4,
    )


@pytest.mark.parametrize("d", ["5 kg", "5"])
def test_l_from_d_invalid_units(d):
    with pytest.raises(pint.DimensionalityError):
        frets.length_from_distance((0, 1), d)


def test_d_et_pint():
    pint.testing.assert_allclose(
        frets.distance_et(12, L=frets.ureg("25.5 in")),
        12.75 * frets.ureg("in"),
    )
    pint.testing.assert_allclose(
        frets.distance_et([12, 24], L="650 mm"),
        np.array([325.0, 487.5]) * frets.ureg("mm"),
    )
    pint.testing.assert_allclose(
        frets.distance_et(12, L='25.5"'),
        12.75 * frets.ureg("in"),
    )
    pint.testing.assert_allclose(
        frets.distance_et(12, L="25.5″"),
        12.75 * frets.ureg("in"),
    )
    pint.testing.assert_allclose(
        frets.distance_et(12, L=pint.Quantity(25.5, "in")),
        12.75 * frets.ureg("in"),
    )


@pytest.mark.parametrize("L", ["5 kg", "25.5"])
def test_d_et_invalid_units(L):
    with pytest.raises(pint.DimensionalityError):
        frets.distance_et(12, L=L)


@pytest.mark.parametrize("L", ["-5 in", "inf in", float("inf")])
def test_d_et_invalid_L(L):
    with pytest.raises(ValueError, match="must be positive"):
        frets.distance_et(12, L=L)


def test_ds_invalid_L():
    with pytest.raises(ValueError, match="must be positive"):
        frets.distances(N=12, L="inf in")


def test_ds_pint():
    ret = frets.distances(N=24, L="650 mm")
    assert ret.loc[12].d == pytest.approx(325.0)
    assert ret.loc[24].d == pytest.approx(487.5)
    assert ret.attrs["units"] == "mm"
    assert "(mm)" in ret.attrs["col_desc"]["d"]


def test_l_from_d_invalid_ab():
    with pytest.raises(ValueError, match="must be different"):
        frets.length_from_distance((0, 0), 10)


@pytest.mark.parametrize("d", [-10, "inf in", float("inf")])
def test_l_from_d_invalid_d(d):
    with pytest.raises(ValueError, match="must be positive"):
        frets.length_from_distance((0, 1), d)


def test_main():
    import runpy
    import warnings

    mod_name = "stringcalc.frets"
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=RuntimeWarning,
            message=rf"{mod_name!r} found in sys\.modules after import of package",
        )

        runpy.run_module(mod_name, run_name="__main__")
