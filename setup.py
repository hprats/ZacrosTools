import os
import sys
from setuptools import setup, find_packages
from zacrostools.version import __version__

# Ensure the zacrostools package is accessible
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

with open("README.md", "r") as f:
    long_description = f.read()

setup(
    name='zacrostools',
    version=__version__,
    description='A Python library for preparing, analysing and visualising kinetic Monte Carlo simulations with Zacros',
    long_description=long_description,
    long_description_content_type='text/markdown',
    packages=find_packages(include=['zacrostools', 'zacrostools.*']),
    url='https://github.com/hprats/ZacrosTools',
    download_url=f'https://github.com/hprats/ZacrosTools/archive/refs/tags/v{__version__}.tar.gz',
    author='Hector Prats',
    author_email='hpratsga@ub.edu',
    keywords=['python', 'chemistry', 'KMC', 'ZACROS'],
    install_requires=['numpy', 'pandas', 'scipy', 'matplotlib', 'packaging'],
    extras_require={
        'dev': ['pytest', 'pytest-cov', 'codecov'],
    }
)
