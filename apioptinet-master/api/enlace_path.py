from collections import deque

from .models import SegmentoEnlace


def analizar_camino_enlace(enlace, segmentos=None):
    """
    Evalua si los segmentos del enlace forman un camino dirigido continuo
    desde el cuarto del extremo A hasta el cuarto del extremo B.
    """
    start_room_id = (
        enlace.puerto_fo_extremo_a.activo.cuarto_id
        if enlace.puerto_fo_extremo_a and enlace.puerto_fo_extremo_a.activo and enlace.puerto_fo_extremo_a.activo.cuarto_id
        else None
    )
    end_room_id = (
        enlace.puerto_fo_extremo_b.activo.cuarto_id
        if enlace.puerto_fo_extremo_b and enlace.puerto_fo_extremo_b.activo and enlace.puerto_fo_extremo_b.activo.cuarto_id
        else None
    )

    if segmentos is None:
        segmentos = SegmentoEnlace.objects.filter(
            enlace_id=enlace.id,
            segmento_eliminado=False
        ).select_related(
            'puerto_1_odf_a__odf__cuarto',
            'odf_b__cuarto'
        ).order_by('id')

    segmentos = list(segmentos)
    total_segmentos = len(segmentos)

    base = {
        'completo': False,
        'incompleto': True,
        'motivo': '',
        'total_segmentos': total_segmentos,
        'start_room_id': start_room_id,
        'end_room_id': end_room_id,
        'room_path': [],
        'odf_path': [],
        'segment_path': [],
        'reachable_room_ids': []
    }

    if not enlace.puerto_fo_extremo_a or not enlace.puerto_fo_extremo_a.activo:
        return {
            **base,
            'motivo': 'No tiene definido el extremo A.'
        }
    if not start_room_id:
        return {
            **base,
            'motivo': 'El activo del extremo A no tiene cuarto definido.'
        }
    if not enlace.puerto_fo_extremo_b or not enlace.puerto_fo_extremo_b.activo:
        return {
            **base,
            'motivo': 'No tiene definido el extremo B.'
        }
    if not end_room_id:
        return {
            **base,
            'motivo': 'El activo del extremo B no tiene cuarto definido.'
        }
    if not segmentos:
        return {
            **base,
            'room_path': [start_room_id],
            'reachable_room_ids': [start_room_id],
            'motivo': 'No tiene segmentos de enlace creados.'
        }

    segment_by_id = {}
    segment_steps = []

    for segmento in segmentos:
        odf_a = segmento.puerto_1_odf_a.odf if segmento.puerto_1_odf_a and segmento.puerto_1_odf_a.odf else None
        odf_b = segmento.odf_b
        if not odf_a or not odf_b or not odf_a.cuarto_id or not odf_b.cuarto_id:
            continue

        source_room_id = odf_a.cuarto_id
        target_room_id = odf_b.cuarto_id
        segment_by_id[segmento.id] = segmento
        segment_steps.append({
            'segment_id': segmento.id,
            'source_room_id': source_room_id,
            'target_room_id': target_room_id,
            'source_odf_id': odf_a.id,
            'target_odf_id': odf_b.id,
            'reversed': False
        })

    def build_adjacency(include_reverse=False):
        adjacency = {}
        for step in segment_steps:
            adjacency.setdefault(step['source_room_id'], []).append(step)
            if include_reverse:
                reverse_step = {
                    'segment_id': step['segment_id'],
                    'source_room_id': step['target_room_id'],
                    'target_room_id': step['source_room_id'],
                    'source_odf_id': step['target_odf_id'],
                    'target_odf_id': step['source_odf_id'],
                    'reversed': True
                }
                adjacency.setdefault(reverse_step['source_room_id'], []).append(reverse_step)
        return adjacency

    def reconstruct_path(target_room, prev):
        room_path = [target_room]
        path_steps = []
        current = target_room
        while prev[current] is not None:
            previous_room, previous_step = prev[current]
            room_path.append(previous_room)
            path_steps.append(previous_step)
            current = previous_room
        room_path.reverse()
        path_steps.reverse()
        return room_path, path_steps

    def build_odf_path(path_steps):
        odf_path = []
        for step in path_steps:
            if step['source_odf_id'] and (not odf_path or odf_path[-1] != step['source_odf_id']):
                odf_path.append(step['source_odf_id'])
            if step['target_odf_id'] and (not odf_path or odf_path[-1] != step['target_odf_id']):
                odf_path.append(step['target_odf_id'])
        return odf_path

    def find_path(include_reverse=False):
        adjacency = build_adjacency(include_reverse)
        queue = deque([start_room_id])
        prev = {start_room_id: None}
        visited = {start_room_id}
        farthest = start_room_id

        while queue:
            current = queue.popleft()
            farthest = current
            if current == end_room_id and current != start_room_id:
                room_path, path_steps = reconstruct_path(current, prev)
                return {
                    'complete': True,
                    'room_path': room_path,
                    'path_steps': path_steps,
                    'visited': visited,
                    'farthest': current
                }

            for step in adjacency.get(current, []):
                neighbor = step['target_room_id']
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                prev[neighbor] = (current, step)
                queue.append(neighbor)

        room_path, path_steps = reconstruct_path(farthest, prev)
        return {
            'complete': False,
            'room_path': room_path,
            'path_steps': path_steps,
            'visited': visited,
            'farthest': farthest
        }

    directed_result = find_path(False)
    undirected_result = directed_result if directed_result['complete'] else find_path(True)
    selected_result = undirected_result if undirected_result['complete'] else directed_result
    path_steps = selected_result['path_steps']
    segment_path = [step['segment_id'] for step in path_steps]
    odf_path = build_odf_path(path_steps)

    if selected_result['complete']:
        return {
            **base,
            'completo': True,
            'incompleto': False,
            'motivo': '',
            'room_path': selected_result['room_path'],
            'odf_path': odf_path,
            'segment_path': segment_path,
            'path_steps': path_steps,
            'reachable_room_ids': sorted(selected_result['visited']),
            'uses_reverse_segments': any(step.get('reversed') for step in path_steps)
        }

    if not segment_steps:
        return {
            **base,
            'room_path': [start_room_id],
            'reachable_room_ids': [start_room_id],
            'path_steps': [],
            'motivo': 'No hay segmentos validos con ODF origen y destino.'
        }

    if not directed_result['path_steps']:
        motivo = 'No existe un segmento que salga desde el cuarto del extremo A.'
    else:
        motivo = 'Los segmentos existentes no forman un camino continuo desde el extremo A hasta el extremo B.'

    return {
        **base,
        'room_path': selected_result['room_path'] or [start_room_id],
        'odf_path': odf_path,
        'segment_path': segment_path,
        'path_steps': path_steps,
        'reachable_room_ids': sorted(selected_result['visited']),
        'uses_reverse_segments': any(step.get('reversed') for step in path_steps),
        'motivo': motivo
    }
