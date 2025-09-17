import subprocess
import sys

# List of required dependencies and their pip names
dependencies = {
    "tkinter": None,  # Standard library, no need to install via pip
    "pyaudio": "pyaudio",
    "numpy": "numpy",
    "matplotlib": "matplotlib",
    "pandas": "pandas",
    "librosa": "librosa",
    "pydub": "pydub",
    "sklearn": "scikit-learn",
    "xgboost": "xgboost",
    "imblearn": "imblearn",
    "seaborn": "seaborn",
    "openpyxl": "openpyxl",
    "serial": "pyserial",
    "tensorflow": "tensorflow",
    "Phidget22": "Phidget22",
    "multiprocessing": None,  # Standard library
    "threading": None,  # Standard library
    "time": None,  # Standard library
    "os": None,  # Standard library
    "re": None,  # Standard library
    "pickle": None,  # Standard library
}

def install_package(package_name):
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
    except subprocess.CalledProcessError as e:
        print(f"Failed to install {package_name}. Error: {e}")

def upgrade_package(package_name):
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", package_name])
    except subprocess.CalledProcessError as e:
        print(f"Failed to upgrade {package_name}. Error: {e}")

def check_and_install_dependencies():
    for package, pip_name in dependencies.items():
        try:
            __import__(package)
            print(f"{package} is already installed.")
        except ImportError:
            if pip_name:
                print(f"{package} not found. Installing...")
                install_package(pip_name)
            else:
                print(f"{package} is a standard library module and should be available.")

def check_outdated_packages():
    print("Checking for outdated packages...")
    try:
        result = subprocess.check_output([sys.executable, "-m", "pip", "list", "--outdated"], universal_newlines=True)
        print("Outdated packages:")
        print(result)
    except subprocess.CalledProcessError as e:
        print(f"Error checking outdated packages: {e}")

if __name__ == "__main__":
    check_and_install_dependencies()
    #check_outdated_packages()
    print("All dependencies are installed and ready.")
