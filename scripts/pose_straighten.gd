extends SkeletonModifier3D
class_name PoseStraighten
# Endireita o tronco nas animacoes de corrida: gira a coluna para tras e devolve a cabeca ao nivel.
# Tambem aplica `pose` (osso -> Quaternion no espaco do modelo, pai antes do filho) por cima da animacao: soco, golpe, alcance da porta.
# E leva as maos ate `hands` ("l"/"r" -> ponto no espaco de `frame`) com IK de dois ossos: agarrar e carregar.

const SPINE := ["spine_01", "spine_02", "spine_03"]
const HEAD := ["neck_01", "Head"]

var lean: float = 0.0 # radianos, alvo
var current: float = 0.0
var lantern_compensate: float = 0.0 # compensa a inclinacao da coluna no braco esquerdo da lanterna
var pose: Dictionary = {}
var hands: Dictionary = {}
var frame: Node3D


func _process_modification_with_delta(delta: float) -> void:
	current = lerpf(current, lean, minf(1.0, delta * 8.0))
	var sk := get_skeleton()
	for bone_name in pose:
		rotate_bone(sk, bone_name, pose[bone_name])
	if frame != null:
		for side in hands:
			solve_arm(sk, side, sk.global_transform.affine_inverse() * (frame.global_transform * hands[side]))
	if absf(current) < 0.001:
		return
	for n in SPINE:
		tilt(sk, n, -current / SPINE.size())
	for n in HEAD:
		tilt(sk, n, current / HEAD.size())
	if lantern_compensate > 0.001:
		tilt(sk, "upperarm_l", current * lantern_compensate)


func tilt(sk: Skeleton3D, bone_name: String, angle: float) -> void:
	rotate_bone(sk, bone_name, Quaternion(Vector3.RIGHT, angle))


func rotate_bone(sk: Skeleton3D, bone_name: String, r: Quaternion) -> void:
	var b := sk.find_bone(bone_name)
	if b < 0:
		return
	var parent_rot := sk.get_bone_global_pose(sk.get_bone_parent(b)).basis.get_rotation_quaternion()
	var local := sk.get_bone_pose_rotation(b)
	sk.set_bone_pose_rotation(b, parent_rot.inverse() * r * parent_rot * local)


## IK de dois ossos: o cotovelo fica para baixo e para fora, a mao para no alcance maximo se o alvo estiver longe.
func solve_arm(sk: Skeleton3D, side: String, target: Vector3) -> void:
	var up := sk.find_bone("upperarm_" + side)
	var low := sk.find_bone("lowerarm_" + side)
	var hand := sk.find_bone("hand_" + side)
	if up < 0 or low < 0 or hand < 0:
		return
	var s := sk.get_bone_global_pose(up).origin
	var e := sk.get_bone_global_pose(low).origin
	var w := sk.get_bone_global_pose(hand).origin
	var l1 := s.distance_to(e)
	var l2 := e.distance_to(w)
	var dir := (target - s).normalized()
	var d := clampf(s.distance_to(target), absf(l1 - l2) + 0.01, l1 + l2 - 0.005)
	var a := (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
	var pole := Vector3(0.5 if side == "l" else -0.5, -1.0, -0.2) # o modelo olha para +Z, a direita dele e -X
	var elbow := s + dir * a + (pole - dir * pole.dot(dir)).normalized() * sqrt(maxf(l1 * l1 - a * a, 0.0))
	rotate_bone(sk, "upperarm_" + side, Quaternion((e - s).normalized(), (elbow - s).normalized()))
	var e2 := sk.get_bone_global_pose(low).origin
	var w2 := sk.get_bone_global_pose(hand).origin
	rotate_bone(sk, "lowerarm_" + side, Quaternion((w2 - e2).normalized(), (s + dir * d - e2).normalized()))
