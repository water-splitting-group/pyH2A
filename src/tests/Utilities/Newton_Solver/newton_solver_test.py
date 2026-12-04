import pytest
import numpy as np
from numba import njit
from pyH2A.Utilities.newton_solver import bounded_newton


@njit
def square_minus(x, a):
    return x**2 - a

@njit
def square_minus_derivative(x, a):
    return 2 * x

@njit
def shifted_arctan(x, shift):
    return np.arctan(x - shift)

@njit
def shifted_arctan_derivative(x, shift):
    return 1 / (1 + (x - shift)**2)

@njit
def no_root(x):
    return x**2 + 1

@njit
def no_root_derivative(x):
    return 2 * x


def test_root():
    assert bounded_newton(square_minus, square_minus_derivative, 0., 10., 10., (2.,)) == pytest.approx(np.sqrt(2), abs=1e-14)


def test_step_out_of_bounds():
    # Plain Newton diverges from x0 = 3: the second step (to ~15) leaves [-5, 5] and is replaced by the midpoint
    assert bounded_newton(shifted_arctan, shifted_arctan_derivative, -5., 5., 3., (1.,)) == pytest.approx(1., abs=1e-14)


def test_no_convergence_raises():
    with pytest.raises(RuntimeError):
        bounded_newton(no_root, no_root_derivative, -1., 1., 0.5, (), maxiter=20)
