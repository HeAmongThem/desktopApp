import webview


def open_window(url: str) -> None:
    webview.create_window("desktopapp", url)
    webview.start()