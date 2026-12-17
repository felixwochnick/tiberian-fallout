# Kriegsschatten und Kriegsnebel – Design

Stand: 2026-12-17, mit Felix abgestimmt.

## Wozu

Bisher sieht jeder – auch die Computergegner – die ganze Karte. Mit Schleier und Nebel lohnt sich
Aufklären, Überraschungsangriffe werden möglich, und das Spiel fühlt sich an wie ein echtes RTS.

- **Kriegsschatten (Schleier)**: schwarz über Gebiet, das noch niemand des Spielers gesehen hat.
- **Kriegsnebel**: Gebiet, das schon gesehen wurde, aber gerade nicht im Blick ist – abgedunkelt,
  gegnerische Einheiten dort unsichtbar.

## Ziele

- Spielbeginn: Karte schwarz bis auf einen weichen Kreis um die eigenen Einheiten und Gebäude, so groß
  wie ihr `Sight=` aus den Regeln; weicher Rand wie im Original.
- Aufgedeckt bleibt aufgedeckt (`ShroudGrow=no`).
- Nebel: Boden, Bäume, Klippen und Tiberium bleiben sichtbar, aber dunkler und grauer; gegnerische
  Einheiten dort unsichtbar, auch auf dem Radar.
- Gegnerische Gebäude unter dem Nebel bleiben so stehen, wie zuletzt gesehen – auch wenn sie inzwischen
  zerstört sind; das merkt man erst beim Wiederhinsehen.
- Radar: Unerkundetes schwarz, Nebel dunkler, Gegner nur, wo man sie gerade sieht.
- Befehle: Einheiten dürfen in den Schleier geschickt werden, außer unterirdischen (`MoveToShroud=no`);
  Gebäude nur auf aufgedeckten Feldern platzieren; was man nicht sieht, kann man weder anklicken noch
  angreifen.
- Verbündete teilen ihre Sicht (`AllyReveal=yes`; bisher gibt es keine Bündnisse, die Sicht ist aber pro
  Spieler bzw. pro Bündnis gedacht).
- Gefechtsdialog: Schalter „Sicht“ neben „Radar“ und „Gelände“ mit drei Stufen: *Offen*, *Schleier*
  (wie das Original, `FogOfWar=no`), *Schleier + Nebel* (Standard). In Missionen immer Schleier + Nebel.
- **Computergegner spielen fair (Variante A)**: Sie sehen nur, was ihre eigenen Einheiten und Gebäude
  sehen (bei *Offen* alles). Die Startpunkte kennen sie weiterhin, finden den Gegner also trotzdem.

## Nicht-Ziele

- Kein nachwachsender Schleier (`ShroudGrow`), keine Lückengeneratoren (gibt es in TS nicht).
- Keine Bündnisse einführen.
- Das Agent-Relay (`tf_state` …) darf weiter alles sehen – es ist ein Entwicklerwerkzeug.

## Anti-Ziele

- Spürbar schlechtere Bildrate.
- Gegner, die man durch den Nebel doch erkennt (Schatten, Rauch, Auswahlrahmen, Radarpunkte, Klickziele).
- Ein Computergegner, der unter dem Nebel nicht mehr angreift oder sich nicht mehr verteidigt.

## Ansätze

1. **Sichtgitter pro Spieler + Shader/Overlay (gewählt)**: Pro Spieler ein Zellgitter (nie gesehen /
   gesehen / jetzt sichtbar), einige Male pro Sekunde aus `Sight=` aller eigenen Objekte neu berechnet.
   Für den Menschen in eine Textur geschrieben (wie die Tiberium-Textur des Bodens), die Boden und ein
   Overlay über der Szene abdunkeln bzw. schwärzen; Gegner werden über ihre Sichtbarkeit ausgeblendet
   (wie getarnte Einheiten heute). Die KI-Sicht filtert dasselbe Gitter.
2. **Bildschirm-Nachbearbeitung über Tiefenpuffer**: genauer an hohen Objekten, aber deutlich
   aufwendiger, und die Logik (KI, Klicks) braucht das Gitter ohnehin.
3. **Nur Objekte ausblenden, kein Schwarz**: billig, aber kein Schleier – verworfen.

## Was dem Umsetzenden überlassen ist

Genaue Abdunklungsfarben, Breite des weichen Rands, Aktualisierungsrate des Gitters, Darstellung der
„zuletzt gesehenen“ Gebäude (eingefrorene Kopie oder eingefrorenes Original), wie Effekte (Schüsse,
Rauch, Explosionen) im Nebel behandelt werden, Tests.
