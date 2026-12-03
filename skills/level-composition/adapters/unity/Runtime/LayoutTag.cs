// Level composition tags for one GameObject. Read by the editor exporter
// (Editor/LevelCompositionUnity.cs). Has no runtime behaviour.
//
// One GameObject with role "layout" marks the focal axis: its position is the
// axis origin and its transform.forward is the axis direction. Optional role
// "arrival" marks where the player enters, facing transform.forward.
using UnityEngine;

namespace LevelComposition
{
    [DisallowMultipleComponent]
    public class LayoutTag : MonoBehaviour
    {
        [Tooltip("hero, axis, ring, subaxis, floor, layout, arrival, or empty")]
        public string role = "";
        [Tooltip("Mirror pair id: exactly two objects, one each side of the axis")]
        public string pair = "";
        [Tooltip("Row id: objects in one straight, evenly spaced line")]
        public string row = "";
        [Tooltip("Height group id: objects that share one height")]
        public string level = "";
        [Tooltip("Ring id: objects on one circle, evenly spaced, facing its centre. The centre object has role 'ring' and the same id.")]
        public string ring = "";
        [Tooltip("If not empty, the object is left out of symmetry rules. Say why.")]
        public string asymmetric = "";
        [Tooltip("Skip grid and rotation snapping")]
        public bool free;
        [Tooltip("Snap the floor position to the grid")]
        public bool gridSnap = true;
        [Tooltip("Skip rotation snapping only")]
        public bool freeRotation;
        [Tooltip("Mirror the yaw of a pair (turn off for objects whose front is sideways)")]
        public bool mirrorYaw = true;
        [Tooltip("Check that the top surface is at standing reach height")]
        public bool interact;
        [Tooltip("This member is the reference for its pair")]
        public bool anchor;
        [Tooltip("Floor id: the object rests on that floor. A floor is an object with role 'floor' and the same id")]
        public string floor = "";
        [Tooltip("Hierarchy path of an object with role 'subaxis': rows, pairs, grid and rotation are checked in its frame")]
        public string subaxis = "";
        [Tooltip("Hierarchy path of the object this one rests on (its support)")]
        public string restsOn = "";
        [Tooltip("With 'restsOn': keep the object square to its support")]
        public bool align;
        [Tooltip("On a support: height of its top surface above its pivot, in metres")]
        public float top;

        [Header("Only used on a ring centre (role 'ring'); 0 = measure")]
        public float ringRadius;
        public int ringCount;
        [Tooltip("in, out or none")]
        public string ringFacing = "in";
        [Tooltip("Declare the ring's phase (angle of the first slot) with ringPhase")]
        public bool useRingPhase;
        public float ringPhase;
        [Tooltip("Ring id whose slots this ring's slots must line up with")]
        public string ringAlign = "";

        [Header("Only used on the layout object")]
        public float grid = 0.25f;
        public float rotationStep = 15f;
    }
}
