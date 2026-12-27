"""Ponto de entrada do aplicativo Windows."""
import sys
from jarvis.__main__ import main

if __name__=="__main__":
    if sys.argv[1:]==["--check-ui"]:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        from jarvis.chat import Chat
        app=QApplication(["JARVIS","-platform","offscreen"])
        ui=Chat(auto=False)
        ui.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        ui.show()
        app.processEvents()
        ok=ui.stats_btn.isHidden() and ui.rail.isHidden() and not ui.grab().isNull()
        ui.stats_btn.click()
        app.processEvents()
        ok=ok and ui.rail.isVisible() and ui.session.server.proc is None
        ui.close()
        from jarvis.companion import Companion
        from jarvis.server import BUNDLE
        bar=Companion(auto=False)
        bar.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        bar.show()
        app.processEvents()
        ok=ok and not bar.standby and not bar.panel.isVisible() and not bar.grab().isNull() and (BUNDLE/"scripts"/"ocr.ps1").is_file()
        bar.close()
        sys.exit(0 if ok else 2)
    sys.argv=[sys.argv[0],"--chat" if sys.argv[1:]==["--chat"] else "--gui"]
    main()
