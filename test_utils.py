# test_utils.py

from utils.storage import create_run_directory

run_dir = create_run_directory("stripe.com")
print(run_dir)
