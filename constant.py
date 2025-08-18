DEFAULT_RUN = 1
PLAY_TIME = 10
PAUSE_TIME = 2
LOADING_TIMEOUT = 20
STABLE_THRESH_HOLD = 10
DEFAULT_URL = 'https://soundcloud.com/decentral-mike/basshead-mix7?in=decentral-mike/sets/spiritual-bass-journey-mixtape'
PLAY_BUTTON_XPATH = '//button[contains(@aria-label, "Play") and contains(@class, "playControls__play")]'
VOLUME_BUTTON_XPATH = '//button[contains(@class, "volume")]'
PLAY_TAB = '//*[contains(@class, "sc-ministats") and contains(@class, "sc-ministats-plays")]'
ENABLE_WAIT=False
REUSE_DRIVER=True  # Set to False for accurate play counting, True for faster execution