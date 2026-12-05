# Tradeville pentru Home Assistant

Aduce portofoliul din contul tău Tradeville în Home Assistant, prin API-ul oficial WebSocket (doar citire: nu cumpără, nu vinde, nu mută bani).

## Instalare
1. HA → Setări → Marketplace → ⋮ → Add from link → linkul acestui repository.
2. Instalează **Tradeville**, apoi repornește HA.
3. Setări → Dispozitive și servicii → Adaugă integrare → **Tradeville** → utilizator și parolă.

Apare senzorul `sensor.tradeville_portofoliu` (numărul de poziții), cu toate pozițiile în atributul `pozitii`.
