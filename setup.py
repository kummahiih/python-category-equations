"""
   @copyright: 2010 - 2026 by Pauli Rikula <pauli.rikula@gmail.com>
   @license: MIT <https://opensource.org/license/mit>
"""

from setuptools import setup
from pathlib import Path

# Read the published documentation without overwriting it on build.
README = Path(__file__).with_name('README.md').read_text(encoding='utf-8')

setup(
    name='python-category-equations',
    version='1.0.0',
    description='python-category-equations',
    long_description=README,
    license="MIT",
    author="Pauli Rikula",
    url='https://github.com/kummahiih/python-category-equations',
    packages=['category_equations'],
    python_requires='~=3.6',
    classifiers=[
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3.6']
)
    