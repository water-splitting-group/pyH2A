from numba import njit

@njit
def bounded_newton(f, fprime, lower, upper, x0, args, xtol=1e-12, maxiter=100):
    '''Newton-Raphson root finding of f(x, *args) = 0 on the interval [lower, upper].
    f and fprime must be njit functions. A step that leaves the interval is replaced by the midpoint
    between the current iterate and the crossed bound.
    '''
    x = x0
    for _ in range(maxiter):
        x_new = x - f(x, *args) / fprime(x, *args)
        if x_new < lower:
            x_new = 0.5 * (x + lower)
        elif x_new > upper:
            x_new = 0.5 * (x + upper)
        if abs(x_new - x) < xtol:
            return x_new
        x = x_new
    raise RuntimeError('bounded_newton did not converge')
