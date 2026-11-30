import os, sys, pytest
sys.path.insert(0, "scripts")
import exodata as X


def test_refuses_outside_exodata(monkeypatch):
    monkeypatch.setattr(X, "require", lambda: None)
    with pytest.raises(ValueError):
        X.subdir(os.path.join(X.VOLUME, "somewhere_else"))
    with pytest.raises(ValueError):
        X.subdir(os.path.join(X.EXODATA, "..", "x"))


def test_missing_drive_raises(monkeypatch):
    monkeypatch.setattr(X, "VOLUME", "/Volumes/__no_such_drive__")
    monkeypatch.setattr(X, "EXODATA", "/Volumes/__no_such_drive__/ExoData")
    assert not X.available()
    with pytest.raises(X.DriveMissing):
        X.require()
    assert not os.path.exists("/Volumes/__no_such_drive__")
