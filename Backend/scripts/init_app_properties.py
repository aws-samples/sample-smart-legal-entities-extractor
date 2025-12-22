# Licensed under the MIT License. See the LICENSE accompanying this file
# for the specific language governing permissions and limitations under
# the License.

"""Creates app_properties.yaml from template for customization."""

import shutil
import os

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(script_dir)
    config = os.path.join(backend_dir, 'app_properties.yaml')
    template = os.path.join(backend_dir, 'app_properties.template.yaml')

    if os.path.exists(config):
        print(f"WARNING: {os.path.basename(config)} already exists")
        if input("Overwrite? (y/N): ").lower().strip() != 'y':
            print("Cancelled.")
            return

    if not os.path.exists(template):
        print(f"ERROR: {os.path.basename(template)} not found")
        return

    shutil.copy(template, config)
    print(f"Created {os.path.basename(config)} from template")
    print("\nNext steps:")
    print(f"1. Edit {os.path.basename(config)} with your settings")
    print("2. Run: python scripts/apply_app_properties.py")

if __name__ == "__main__":
    main()
