import sys
import time
from helper import *
from constant import *
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains

class SoundCloudBot:
    def __init__(self, count, url):
        self.count = count
        self.url = url
        self.stop_time = 0
        self.prev_play_count = 0
        self.curr_play_count = 0
        self.stable_count = 0
        self.driver = None
        self.elements_cache = {}

    def run(self):
        if REUSE_DRIVER:
            # Efficient mode: reuse driver across all runs
            self.__start()
            try:
                for cur_run in range(self.count):
                    self.__print_run(cur_run)
                    self.one_run()
            finally:
                self.__close()
        else:
            # Accurate counting mode: fresh session for each run
            for cur_run in range(self.count):
                self.__print_run(cur_run)
                try:
                    self.__start()
                    self.one_run()
                finally:
                    self.__close()

    def one_run(self):
            if REUSE_DRIVER and not self.driver:
                self.__wait_till_ready()
            elif not REUSE_DRIVER:
                self.__wait_till_ready()
            elif REUSE_DRIVER:
                # Refresh page to simulate new session for play counting
                self.driver.refresh()
                time.sleep(3)
                self.__handle_popups()
            
            # Handle any popups that might appear before each action
            self.__handle_popups()
            
            self.__mute()
            self.__play()
            self.__print_play_count()
            self.__wait_for_sc_server_to_update()
            self.__pause()

    def __print_run(self, cur_run):
            decorater = "=" * 50
            print("\n\n\n")
            print(decorater + " Current Run: " + str(cur_run + 1) + " " + decorater)

    def __start(self):
        if not self.driver:
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
            self.driver.get(self.url)
            time.sleep(5)  # Give page time to fully load
            print(f"Page title: {self.driver.title}")
            self.__handle_popups()
            print("Page loaded successfully")

    def __wait_till_ready(self):
        try:
            # Wait for play button to be present and clickable
            element_clickable = EC.element_to_be_clickable((By.XPATH, PLAY_BUTTON_XPATH))
            WebDriverWait(self.driver, LOADING_TIMEOUT).until(element_clickable)
            print("Play button is ready and clickable.")
        except TimeoutException:
            print("Timed out waiting for play button to become clickable.")
            # Try to wait a bit more and check if button becomes enabled
            time.sleep(5)

        try:
            # Wait for volume button (but don't require it to be clickable)
            element_present = EC.presence_of_element_located((By.XPATH, VOLUME_BUTTON_XPATH))
            WebDriverWait(self.driver, LOADING_TIMEOUT).until(element_present)
            print("Volume button loaded.")
        except TimeoutException:
            print("Volume button not found - will skip muting.")

    def __handle_popups(self):
        """Handle login popups, cookie consent, and other modal dialogs"""
        popup_selectors = [
            # Login popup close buttons
            '//button[contains(@aria-label, "Close")]',
            '//button[contains(@class, "close")]',
            '//*[contains(@class, "modal")]//button[contains(text(), "×")]',
            '//*[contains(@class, "modal")]//button[contains(@class, "close")]',
            
            # Skip/dismiss buttons
            '//button[contains(text(), "Skip")]',
            '//button[contains(text(), "Later")]',
            '//button[contains(text(), "Not now")]',
            '//button[contains(text(), "Continue without")]',
            
            # Cookie consent
            '//button[contains(text(), "Accept")]',
            '//button[contains(text(), "Got it")]',
            '//button[contains(text(), "OK")]'
        ]
        
        for selector in popup_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                if elements:
                    for element in elements:
                        try:
                            if element.is_displayed() and element.is_enabled():
                                element.click()
                                print(f"✓ Dismissed popup with selector: {selector}")
                                time.sleep(1)
                                return  # Exit after first successful dismiss
                        except:
                            continue
            except:
                continue
        
        # Also try pressing Escape key to close modals
        try:
            from selenium.webdriver.common.keys import Keys
            self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
            print("✓ Sent Escape key to dismiss modals")
            time.sleep(1)
        except:
            pass

    def __get_element(self, element_key, xpath, use_cache=True):
        if use_cache and element_key in self.elements_cache:
            try:
                # Verify cached element is still valid
                elem = self.elements_cache[element_key]
                elem.is_enabled()  # This will throw if element is stale
                return elem
            except:
                # Element is stale, remove from cache
                del self.elements_cache[element_key]
        
        self.elements_cache[element_key] = self.driver.find_element(By.XPATH, xpath)
        return self.elements_cache[element_key]

    def __mute(self):
        try:
            # Wait for volume button to be clickable
            WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, VOLUME_BUTTON_XPATH))
            )
            volume_button = self.__get_element('volume_button', VOLUME_BUTTON_XPATH)
            volume_button.click()
            print("Volume muted successfully.")
        except Exception as e:
            print(f"Could not mute volume: {e}")
            # Continue without muting

    def __play(self):
        try:
            # Try multiple play button selectors
            play_selectors = [
                '//button[contains(@aria-label, "Play") and contains(@class, "playControls__play")]',
                '//button[contains(@aria-label, "Play")]',
                '//button[contains(@class, "playControls__play")]',
                '//*[contains(@class, "playControls")]//button[contains(@class, "play")]'
            ]
            
            play_button = None
            for selector in play_selectors:
                try:
                    # Wait for button to be present
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    
                    buttons = self.driver.find_elements(By.XPATH, selector)
                    if buttons:
                        for btn in buttons:
                            if btn.is_displayed():
                                play_button = btn
                                print(f"Found play button with selector: {selector}")
                                break
                        if play_button:
                            break
                except:
                    continue
            
            if not play_button:
                print("Could not find any play button!")
                return
            
            # Use JavaScript click to bypass disabled state
            self.driver.execute_script("arguments[0].click();", play_button)
            print("✓ Play button clicked successfully with JavaScript!")
            
        except Exception as e:
            print(f"Play failed: {e}")
            return
        
        self.__smart_wait_for_playback()
    
    def __print_play_count(self):
        play_count_tab = self.__get_element('play_count_tab', PLAY_TAB)
        print("Current track played count: " + play_count_tab.text)
        self.curr_play_count = get_number_from_str(play_count_tab.text)
    
    def __wait_for_sc_server_to_update(self):
        if not ENABLE_WAIT:
            return
        if self.prev_play_count >= self.curr_play_count:
            self.stop_time += 1
            self.stable_count = 0
            time.sleep(self.stop_time)
        else:
            self.stable_count += 1

        if self.stable_count >= STABLE_THRESH_HOLD and self.stop_time > 0:
            self.stop_time -= 1

        print("Play time extends by " + str(self.stop_time) + " seconds.")
        self.prev_play_count = self.curr_play_count

    def __smart_wait_for_playback(self):
        start_time = time.time()
        while time.time() - start_time < PLAY_TIME:
            try:
                play_count_element = self.__get_element('play_count_tab', PLAY_TAB)
                current_count = get_number_from_str(play_count_element.text)
                if current_count > self.curr_play_count:
                    print(f"Play count updated from {self.curr_play_count} to {current_count}")
                    break
                time.sleep(1)
            except:
                time.sleep(1)
        
        remaining_time = PLAY_TIME - (time.time() - start_time)
        if remaining_time > 0:
            time.sleep(remaining_time)

    def __pause(self):
        try:
            # Try multiple pause button selectors
            pause_selectors = [
                '//button[contains(@aria-label, "Pause")]',
                '//button[contains(@aria-label, "Play")]', 
                '//button[contains(@class, "playControls__play")]',
                '//button[contains(@class, "pause")]',
                '//*[contains(@class, "playControls")]//button[1]'  # First button in play controls
            ]
            
            pause_button = None
            for selector in pause_selectors:
                try:
                    buttons = self.driver.find_elements(By.XPATH, selector)
                    if buttons:
                        for btn in buttons:
                            if btn.is_displayed() and btn.is_enabled():
                                pause_button = btn
                                print(f"Found pause button with selector: {selector}")
                                break
                        if pause_button:
                            break
                except:
                    continue
            
            if pause_button:
                # Use JavaScript click for pause
                self.driver.execute_script("arguments[0].click();", pause_button)
                print("✓ Paused successfully!")
            else:
                print("Could not find pause button - track may have finished")
            
        except Exception as e:
            print(f"Pause failed: {e}")
            
        self.__smart_wait_after_pause()

    def __smart_wait_after_pause(self):
        try:
            WebDriverWait(self.driver, PAUSE_TIME).until(
                EC.element_to_be_clickable((By.XPATH, PLAY_BUTTON_XPATH))
            )
        except TimeoutException:
            time.sleep(PAUSE_TIME)

    def __close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                # Force close if normal quit fails
                try:
                    self.driver.service.stop()
                except:
                    pass
            finally:
                self.driver = None
                self.elements_cache.clear()
                print("Browser session closed.")

def main():
    run_count = DEFAULT_RUN
    url = DEFAULT_URL
    if len(sys.argv) > 1:
        run_count = int(sys.argv[1])
    if len(sys.argv) > 2:
        url = sys.argv[2]
    print("Run: " + str(run_count))
    print("Url: " + url)

    bot = SoundCloudBot(run_count, url)
    bot.run()

if __name__ == "__main__":
    main()