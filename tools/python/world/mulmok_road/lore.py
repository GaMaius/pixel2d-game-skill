"""물목 나루 길의 수첩(여행기의 겪은 일·지금 하려는 일·마음에 걸리는 것). 첫 등불(order 1) 뒤에 잇는다(order 2).

여기 적는 사실(saw_scale_cart, saw_tower …)은 길의 살필 것이 세운다(road1~3). 곤의 저울(M3-4)과 솔재를 넘는 것들(M3-6)이 이어받는다.
"""
from worldkit.dsl import journal_line as j

journal = {
    "order": 2,
    "story": [
        j("saw_scale_cart", "물목 나루 길에서 은빛 저울 낙인이 찍힌 곡식 자루를 보았다. 수레는 떨어진 것을 줍지 않고 갔다."),
        j("saw_tower", "내리막 어깨에서 강에 잠긴 돌탑을 내려다보았다. 꼭대기에 빈 등 받침."),
        j("saw_stake", "길섶의 측량 말뚝에 \"ㄹ.ㅎ.\"라는 표식이 있었다."),
        j("saw_drift_lamp", "개울에 수호청의 유리 등이 떠내려와 있었다. 위쪽에서 등이 꺼지고 있다."),
        j("met_pira_road", "개울가에서 행상 피라를 만났다. 물목 장은 닷새에 한 번이라고 했다."),
        j("saw_coach_board", "둑길의 역마차 정류장. 바람결행에는 \"등 꺼짐, 쉼\"이라고 적혀 있었다."),
        j("saw_tower_near", "물가까지 내려가 잠긴 등탑을 건너다보았다. 문은 물 아래에 있다."),
        j("saw_far_dark", "야영지에서 보니 솔재로 오르는 길의 등불이 하나씩 꺼지며 내려오고 있었다."),
        j("saw_night_cart", "밤에 은저울 상회의 수레가 등불을 달고 바람결 쪽으로 올라갔다."),
        j("saw_tower_light", "야영지에서 잠긴 등탑 쪽에 불빛이 한 번 깜박이는 것을 보았다(잘못 봤을지도)."),
    ],
    "leads": [
        # 이야기의 큰길: 첫 등불을 마친 뒤, 물목 나루에 닿기 전(닿은 뒤는 mulmok 의 수첩이 잇는다)
        j("slice_done&!reached_mulmok&reason==1", "남쪽 길로 반나절 가면 물목 나루다. 사람을 찾는다면 장터부터. 리오의 아버지도 거기 있다.", main=True),
        j("slice_done&!reached_mulmok&reason==2", "남쪽 길로 반나절 가면 물목 나루다. 리오의 지도는 거기서 끝난다.", main=True),
        j("slice_done&!reached_mulmok", "남쪽 길로 반나절 가면 물목 나루다.", main=True),
        # 마음에 걸리는 것
        j("saw_scale_cart", "은빛 저울 낙인 — 은저울 상회. 수레가 바람결 쪽으로 무엇을 받으러 오르내리나."),
        j("saw_tower&!saw_tower_near", "강에 잠긴 돌탑. 둑길에서 물가로 내려가면 가까이 보일까."),
        j("saw_drift_lamp", "꺼진 등이 개울을 따라 내려온다. 바람골 쪽에서 무엇이 넓어지고 있다."),
        j("heard_tower_cry", "통발 주인의 나무패 — \"저 탑은 밤에 운다.\""),
        j("saw_tower_light", "잠긴 등탑에 불빛 — 누가 있나, 무엇이 있나."),
        j("saw_night_cart&!gon_paid&!mill_lost", "은저울 수레는 밤에 무엇을 실으러 바람결로 오르나."),
    ],
}
