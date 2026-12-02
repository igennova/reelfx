"""Colour themes for the clean look: giant word colour(s), caption highlight, background treatment."""
# word: giant word fill (alternates a/b per beat), hi: active caption word, bg: CSS filter on the background plate
THEMES = {
    'yellow': dict(word=['#FFD400', '#FFFFFF'], hi='#FFD400', bg='brightness(0.72) saturate(0.85)'),
    'red':    dict(word=['#FF2E3B', '#FFFFFF'], hi='#FF3B47', bg='brightness(0.62) saturate(0.7)'),
    'lime':   dict(word=['#B8FF2E', '#FFFFFF'], hi='#B8FF2E', bg='brightness(0.66) saturate(0.75)'),
    'cyan':   dict(word=['#2EE6FF', '#FFFFFF'], hi='#2EE6FF', bg='brightness(0.66) saturate(0.8) hue-rotate(-8deg)'),
    'pink':   dict(word=['#FF4FD8', '#FFFFFF'], hi='#FF6BDF', bg='brightness(0.66) saturate(0.8)'),
    'orange': dict(word=['#FF8A1F', '#FFE2B8'], hi='#FF9A2E', bg='brightness(0.68) saturate(0.85) sepia(0.12)'),
    'purple': dict(word=['#A35CFF', '#E9DBFF'], hi='#B57BFF', bg='brightness(0.62) saturate(0.75)'),
    'mono':   dict(word=['#FFFFFF', '#BDBDBD'], hi='#FFFFFF', bg='grayscale(1) brightness(0.6) contrast(1.1)'),
    'fire':   dict(word=['#FF5A1F', '#FFD400'], hi='#FFB21F', bg='brightness(0.6) saturate(0.9) sepia(0.2)'),
}
