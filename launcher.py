"""Ponto de entrada do aplicativo Windows."""
import sys
from jarvis.__main__ import main

if __name__=="__main__":
    sys.argv=[sys.argv[0],"--chat"]
    main()
