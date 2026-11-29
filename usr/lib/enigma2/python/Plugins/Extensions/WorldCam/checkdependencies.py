import subprocess
from importlib.util import find_spec
from shutil import which
from os.path import exists

# Dictionary of required components
REQUIRED_PACKAGES = {
    "ffmpeg": "ffmpeg",
    "exteplayer3": "exteplayer3",
    "streamlink": "streamlink",
    "yt-dlp": "yt-dlp",
    "youtube-dl": "youtube-dl",
    "gstplayer": "gst-play-1.0",
    "requests": "requests",
    "serviceapp": "/etc/enigma2/serviceapp.conf",
    "streamlinkwrapper": "/usr/lib/enigma2/python/Plugins/Extensions/StreamlinkWrapper",
    "ytdlpwrapper": "/usr/lib/enigma2/python/Plugins/Extensions/YtdlpWrapper",
    "ytdlwrapper": "/usr/lib/enigma2/python/Plugins/Extensions/YtdlWrapper",
}

# Packages to install via opkg if missing
OPKG_PACKAGES = [
    "ffmpeg",
    "exteplayer3",
    "enigma2-plugin-systemplugins-serviceapp",
    "gstplayer",
    "streamlink",
    "enigma2-plugin-extensions-streamlinkwrapper",
    "enigma2-plugin-extensions-ytdlpwrapper",
    "enigma2-plugin-extensions-ytdlwrapper",
    "{py}-yt-dlp",
    "{py}-youtube-dl",
    "{py}-requests",
    "gstreamer1.0-plugins-good",
    "gstreamer1.0-plugins-bad",
    "gstreamer1.0-plugins-ugly",
    "gstreamer1.0-libav"
]


def get_python_variant():
    return "python3" if which("python3") else "python"


def _has_binary(binary_name):
    """Check if a binary exists in PATH or common locations."""
    if which(binary_name) is not None:
        return True
    for path in (f"/usr/bin/{binary_name}", f"/usr/local/bin/{binary_name}"):
        if exists(path):
            return True
    return False


def _has_python_module(module_name):
    """Check if a Python module is installed."""
    try:
        return find_spec(module_name) is not None
    except Exception:
        return False


def _has_ytdlp():
    """yt-dlp is usable if either the binary or the Python module is available."""
    if _has_binary("yt-dlp"):
        return True
    return _has_python_module("yt_dlp")


def check_requirements(logger=None):
    """
    Check optional dependencies needed for YouTube/Streamlink playback.
    Returns a list of missing component names (str).
    """
    missing = []

    # 1. ffmpeg (Essential for PNG conversion)
    if not _has_binary("ffmpeg"):
        missing.append("ffmpeg")

    # 2. yt-dlp (Essential for YouTube)
    if not _has_ytdlp():
        missing.append("yt-dlp")

    # 3. streamlink (Essential for Skyline and Bouquets)
    if not _has_python_module("streamlink"):
        missing.append("streamlink")

    # 4. requests (Essential for faster scraping)
    if not _has_python_module("requests"):
        missing.append("requests")

    if logger and missing:
        logger.warning("Missing optional components: " + ", ".join(missing))
    return missing


def install_missing_packages(missing, logger=None):
    python_variant = get_python_variant()
    try:
        subprocess.call(["opkg", "update"])
        for pkg in OPKG_PACKAGES:
            name = pkg.replace("{py}", python_variant)
            # Clean the package name to match the 'missing' list
            base = name.split("/")[-1].replace("enigma2-plugin-extensions-",
                                               "").replace("{py}-", "").replace(python_variant + "-", "")
            
            # If the component is missing, install it
            if base in missing or base.split("-")[0] in missing:
                cmd = ["opkg", "install", name]
                if logger:
                    logger.info("Installing: " + " ".join(cmd))
                subprocess.call(cmd)
        return True
    except Exception as e:
        if logger:
            logger.error("Failed to install packages: " + str(e))
        return False
