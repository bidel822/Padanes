class_name Ent
extends RefCounted
# Base comune di tutte le entità: i campi usati "a papera" dal codice JS
var x := 0.0
var y := 0.0
var z := 0.0
var r := 10.0
var vx := 0.0
var vy := 0.0
var kx := 0.0
var ky := 0.0
var dead := false
var prop = null
var hp := 0.0
var maxHp := 1.0
var isBoss := false
var flying := false
var air := false
var state := ""
var face := 0.0
var flash := 0.0
var squash := 0.0
var walk := 0.0
var moving := false
var windup := false
var _hitWall := false
var burnT := 0.0
var burnDps := 0.0
var burnSrc = null
var poisoned := false
var bleeding := false
var slowT := 0.0
var slow := 0.0
var stunT := 0.0
var st := 0.0
var blockT := -99.0
var look = null
var def = null
var id := ""
var idx := -1
var team := ""

func hurt(_dmg, _src = null, _why = null) -> bool: return false
