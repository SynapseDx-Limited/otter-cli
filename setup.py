from setuptools import setup, find_packages

VERSION = '0.1.2' 
DESCRIPTION = 'Unofficial Otter.ai Python API and CLI'

setup(
        name="otterai", 
        version=VERSION,
        author="Chad Lohrli",
        description=DESCRIPTION,
        packages=find_packages(),
        install_requires=[
            'requests',
            'requests_toolbelt',
            'click>=8.0',
            'keyring>=23.0',
            'tabulate>=0.9',
            'tqdm>=4.0',
        ],
        entry_points={
            'console_scripts': [
                'otter=otter_cli.cli:main',
            ],
        },
        keywords=['python', 'otterai', 'api', 'cli', 'transcription']
)