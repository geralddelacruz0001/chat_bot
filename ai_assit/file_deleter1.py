
import os

def file_deleter():

    folder = os.getcwd()

    print("=" * 40)
    print("       PYTHON FILE DELETER")
    print("=" * 40)
    print(f"Folder: {folder}")

    while True:

        files = [
            f for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f))
            and f != os.path.basename(__file__)
        ]

        print("\n===== REMAINING FILES =====")

        if not files:
            print("No remaining files!")
            break

        for index, filename in enumerate(files, start=1):
            print(f"{index}. {filename}")

        print("\n0. Exit")

        choice = input("\nSelect file number to delete: ").strip()

        if choice == "0":
            print("\nExiting File Deleter...")
            break

        if not choice.isdigit():
            print("Invalid input!")
            continue

        number = int(choice)

        if number < 1 or number > len(files):
            print("Invalid file number!")
            continue

        filename = files[number - 1]
        filepath = os.path.join(folder, filename)

        confirm = input(
            f"Confirm deletion of {filename}? (yes/no): "
        ).strip().lower()

        if confirm == "yes":

            try:
                os.remove(filepath)
                print(f"\nSuccessfully deleted: {filename}")

            except OSError as error:
                print(f"\nDeletion failed: {error}")

        else:
            print("\nDeletion cancelled.")

        print("\nRefreshing file list...")

if __name__ == "__main__":
    file_deleter()
