"""The hints under a failing GPU exercise (gpu_gym/diagnose.py). They work on plain tensors, so no GPU is needed."""

import pytest

torch = pytest.importorskip("torch")

from gpu_gym.diagnose import output_hint  # noqa: E402

NAN = float("nan")


def hint(got, want):
    return output_hint(got, want, 1e-5, 1e-5)


def test_a_right_answer_has_no_hint():
    x = torch.rand(100)
    assert hint(x, x.clone()) is None


def test_unwritten_outputs():
    want = torch.rand(1000)
    assert "never set to 0" in hint(torch.full((1000,), NAN), want)
    got = want.clone()
    got[768:] = NAN
    assert "last 232 of 1000" in hint(got, want)
    got = want.clone()
    got[::7] = NAN
    assert "143 of 1000" in hint(got, want)
    ints = torch.arange(10, dtype=torch.int32)
    assert "No element was written" in hint(torch.full((10,), 2**31 - 1, dtype=torch.int32), ints)


def test_an_expected_largest_integer_is_not_called_unwritten():
    want = torch.tensor([127, 1, 2, 3], dtype=torch.int8)
    assert "never" not in (hint(torch.tensor([127, 1, 2, 9], dtype=torch.int8), want) or "")


def test_right_values_in_the_wrong_places():
    want = torch.arange(12.0).reshape(3, 4)
    assert "transposed" in hint(want.T.reshape(3, 4), want)
    assert "wrong places" in hint(want.flatten().flip(0), want.flatten())


def test_a_constant_factor():
    want = torch.linspace(-1, 1, 101)
    assert "0.5 times" in hint(want * 0.5, want)
    assert hint(want + 1, want) is None


def test_boundaries():
    want = torch.rand(1000) + 1
    got = want.clone()
    got[256:] += torch.rand(744) + 1
    assert "first 256 values are right" in hint(got, want)
    want = torch.rand(200, 333) + 1
    got = want.clone()
    got[192:] += torch.rand(8, 333)
    assert "last 8 of 200 rows" in hint(got, want)
    got = want.clone()
    got[:, 320:] += torch.rand(200, 13) + 0.1
    assert "last 13 of 333 columns" in hint(got, want)


def test_noise_gets_no_guess():
    torch.manual_seed(0)
    assert hint(torch.rand(500), torch.rand(500)) is None
