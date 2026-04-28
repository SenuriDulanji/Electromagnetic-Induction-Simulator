import bpy
import math
from bpy.props import FloatProperty, IntProperty, BoolProperty

# ========== Properties ==========
class FaradayProperties(bpy.types.PropertyGroup):
    turns: IntProperty(name="Turns (N)", default=100, min=1, max=10000,
                       description="Number of turns in the coil - more turns = higher EMF")
    motion_range: FloatProperty(name="Motion Range", default=20.0, min=1.0, max=100.0,
                                description="Total distance the magnet travels back and forth")
    motion_speed: FloatProperty(name="Motion Speed (m/s)", default=2.0, min=0.1, max=50.0,
                                description="Speed of linear motion - faster = higher EMF")
    coil_area: FloatProperty(name="Coil Area (m²)", default=1.0, min=0.01, max=100.0,
                             description="Cross-sectional area of coil - larger area = higher EMF")
    field_strength: FloatProperty(name="Magnetic Field (T)", default=1.0, min=0.1, max=10.0,
                                  description="Strength of magnetic field - stronger field = higher EMF")
    coil_angle: FloatProperty(name="Coil Angle (θ)", default=0.0, min=0.0, max=90.0,
                              description="Angle between conductor motion and magnetic field (in degrees)")
    bulb_scale: FloatProperty(name="Bulb Sensitivity", default=1.0, min=0.1, max=20.0)
    reverse_polarity: BoolProperty(name="Reverse Magnet Polarity", default=False,
                                   description="Reverse magnetic pole orientation")
    reverse_motion: BoolProperty(name="Reverse Motion Direction", default=False,
                                 description="Reverse direction of movement")
    auto_reset: BoolProperty(name="Auto Reset on Stop", default=False)

    # Runtime
    simulate: BoolProperty(name="Simulating", default=False)
    emf: FloatProperty(name="EMF", default=0.0)
    velocity: FloatProperty(name="Velocity", default=0.0)
    prev_x: FloatProperty(default=0.0)
    time: FloatProperty(default=0.0)
    max_emf: FloatProperty(name="Peak EMF", default=0.0)

# ========== Simulation Handler ==========
def faraday_frame_handler(scene):
    props = scene.faraday_props
    if not props.simulate:
        return

    # Objects
    magnet_empty = bpy.data.objects.get("magnet_Empty")
    magnet_obj = bpy.data.objects.get("Magnet")
    coil_obj = bpy.data.objects.get("Coil")

    if not magnet_empty or not magnet_obj:
        print("Magnet objects not found.")
        return

    dt = 1.0 / scene.render.fps
    props.time += dt

    # ========== SINUSOIDAL MOTION ==========
    A = props.motion_range / 2
    period = 2 * A / props.motion_speed
    omega = 2 * math.pi / period

    new_x = A * math.sin(omega * props.time)
    velocity = A * omega * math.cos(omega * props.time)

    if props.reverse_motion:
        new_x = -new_x
        velocity = -velocity

    magnet_empty.location.x = new_x
    props.velocity = velocity
    props.prev_x = new_x

    # ========== ROTATE MAGNET FOR POLARITY ==========
    if props.reverse_polarity:
        magnet_obj.rotation_euler.y = math.pi  # 180° around Y-axis
    else:
        magnet_obj.rotation_euler.y = 0

    # ========== COIL ROTATION (based on θ) ==========
    if coil_obj:
        theta_rad = math.radians(props.coil_angle)
        coil_obj.rotation_euler.z = theta_rad

    # ========== EMF CALCULATION (with cosθ) ==========
    B = props.field_strength
    N = props.turns
    A_coil = props.coil_area
    theta_rad = math.radians(props.coil_angle)
    cos_theta = math.cos(theta_rad)
    polarity_factor = -1 if props.reverse_polarity else 1

    emf = -N * B * A_coil * velocity * cos_theta * polarity_factor
    props.emf = emf
    if abs(emf) > props.max_emf:
        props.max_emf = abs(emf)

    # ========== BULB FEEDBACK ==========
    try:
        bulb_mat = bpy.data.materials.get('Bulb_Mat')
        if bulb_mat and bulb_mat.node_tree:
            emission_node = bulb_mat.node_tree.nodes.get("Emission")
            if emission_node:
                brightness = max(0.5, min(10.0, abs(emf * props.bulb_scale)))
                emission_node.inputs['Strength'].default_value = brightness
    except Exception as e:
        print(f"Bulb material update error: {e}")

    # ========== POLARITY SIGNS ==========
    try:
        plus_L = bpy.data.collections['A1'].objects['plus_L']
        minus_L = bpy.data.collections['A1'].objects['minus_L']
        plus_R = bpy.data.collections['A2'].objects['plus_R']
        minus_R = bpy.data.collections['A2'].objects['minus_R']

        if emf > 0:
            plus_L.hide_viewport = plus_L.hide_render = False
            minus_L.hide_viewport = minus_L.hide_render = True
            plus_R.hide_viewport = plus_R.hide_render = True
            minus_R.hide_viewport = minus_R.hide_render = False
        else:
            plus_L.hide_viewport = plus_L.hide_render = True
            minus_L.hide_viewport = minus_L.hide_render = False
            plus_R.hide_viewport = plus_R.hide_render = False
            minus_R.hide_viewport = minus_R.hide_render = True
    except KeyError as e:
        print(f"Polarity sign object not found: {e}")

# ========== UI Panel ==========
class VIEW3D_PT_FaradaySimulation(bpy.types.Panel):
    bl_label = "Faraday Induction Simulation"
    bl_idname = "VIEW3D_PT_faraday_sim"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Faraday"

    def draw(self, context):
        layout = self.layout
        props = context.scene.faraday_props

        # Motion Control
        box = layout.box()
        box.label(text="Motion Control:", icon='ORIENTATION_GIMBAL')
        box.prop(props, "motion_range")
        box.prop(props, "motion_speed")
        box.prop(props, "reverse_polarity")

        # EMF Factors
        box = layout.box()
        box.label(text="EMF Factors:", icon='PHYSICS')
        box.prop(props, "field_strength")
        box.prop(props, "turns")
        box.prop(props, "coil_area")
        box.prop(props, "coil_angle")  # <-- added slider for θ

        # Visual Controls
        box = layout.box()
        box.prop(props, "auto_reset")

        # Current values
        box = layout.box()
        box.label(text="Current Values:", icon='INFO')
        col = box.column(align=True)
        col.label(text=f"EMF: {props.emf:.2f} V")
        col.label(text=f"Peak EMF: {props.max_emf:.2f} V")
        col.label(text=f"Current Velocity: {props.velocity:.2f} m/s")

        # Control buttons
        layout.separator()
        row = layout.row()
        row.operator("faraday.start", icon='PLAY')
        row.operator("faraday.stop", icon='PAUSE')
        layout.operator("faraday.reset", icon='FILE_REFRESH')

# ========== Operators ==========
class FARADAY_OT_Start(bpy.types.Operator):
    bl_idname = "faraday.start"
    bl_label = "Start Simulation"
    bl_description = "Start the electromagnetic induction simulation"
    def execute(self, context):
        props = context.scene.faraday_props
        props.simulate = True
        props.time = 0.0
        bpy.ops.screen.animation_play()
        self.report({'INFO'}, "Simulation started")
        return {'FINISHED'}

class FARADAY_OT_Stop(bpy.types.Operator):
    bl_idname = "faraday.stop"
    bl_label = "Stop Simulation"
    bl_description = "Stop the electromagnetic induction simulation"
    def execute(self, context):
        props = context.scene.faraday_props
        props.simulate = False
        bpy.ops.screen.animation_cancel(restore_frame=False)
        
                # Reset bulb emission to 0 when simulation stops
        bulb_mat = bpy.data.materials.get('Bulb_Mat')
        if bulb_mat and bulb_mat.node_tree:
            emission_node = bulb_mat.node_tree.nodes.get("Emission")
            if emission_node:
                emission_node.inputs['Strength'].default_value = 0.0

        if props.auto_reset:
            bpy.ops.faraday.reset()
        self.report({'INFO'}, "Simulation stopped")
        return {'FINISHED'}

class FARADAY_OT_Reset(bpy.types.Operator):
    bl_idname = "faraday.reset"
    bl_label = "Reset Simulation"
    bl_description = "Reset simulation to initial state"
    def execute(self, context):
        props = context.scene.faraday_props
        props.simulate = False
        props.prev_x = props.emf = props.velocity = props.time = props.max_emf = 0.0

        magnet_empty = bpy.data.objects.get("magnet_Empty")
        magnet_obj = bpy.data.objects.get("Magnet")
        coil_obj = bpy.data.objects.get("Coil")

        if magnet_empty: magnet_empty.location.x = 0
        if magnet_obj: magnet_obj.rotation_euler.y = 0
        if coil_obj: coil_obj.rotation_euler.x = 0
        
         # Reset bulb emission to 0 when simulation stops
        bulb_mat = bpy.data.materials.get('Bulb_Mat')
        if bulb_mat and bulb_mat.node_tree:
            emission_node = bulb_mat.node_tree.nodes.get("Emission")
            if emission_node:
                emission_node.inputs['Strength'].default_value = 0.0


        try:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        except:
            pass

        self.report({'INFO'}, "Simulation reset")
        return {'FINISHED'}

# ========== Registration ==========
classes = (
    FaradayProperties,
    FARADAY_OT_Start,
    FARADAY_OT_Stop,
    FARADAY_OT_Reset,
    VIEW3D_PT_FaradaySimulation
)

def register():
    for cls in classes: bpy.utils.register_class(cls)
    bpy.types.Scene.faraday_props = bpy.props.PointerProperty(type=FaradayProperties)
    if faraday_frame_handler not in bpy.app.handlers.frame_change_pre:
        bpy.app.handlers.frame_change_pre.append(faraday_frame_handler)

def unregister():
    for cls in reversed(classes): bpy.utils.unregister_class(cls)
    del bpy.types.Scene.faraday_props
    if faraday_frame_handler in bpy.app.handlers.frame_change_pre:
        bpy.app.handlers.frame_change_pre.remove(faraday_frame_handler)

if __name__ == "__main__":
    register()
