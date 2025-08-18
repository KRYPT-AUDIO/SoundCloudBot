import re

def get_number_from_str(s):
    numbers = re.findall(r'\d+', s)
    return int(''.join(numbers)) if numbers else 0