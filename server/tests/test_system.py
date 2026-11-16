from database import get_or_create_secret_key, initialize

from tests.support import GymMasterTestCase

class SystemApiTests(GymMasterTestCase):

    def test_secret_key_is_stable_across_initialization(self):
        key = get_or_create_secret_key()
        initialize()
        self.assertEqual(get_or_create_secret_key(), key)

