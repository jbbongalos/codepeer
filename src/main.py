import flet as ft


def main(page: ft.Page):
    page.title = "CodePeer"
    page.add(ft.Text("CodePeer is running"))


if __name__ == "__main__":
    ft.run(main)
