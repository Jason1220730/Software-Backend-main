# Copyright 2026. All rights reserved.
# Author: Jason1220730
# Date: 2026/10/11
# Time: 下午9:43
# descript:
from abc import ABC, abstractmethod

# ---------------------- 定义监听接口（所有模块必须实现该接口） ----------------------
class IMessageListener(ABC):
    """
    消息监听接口
    所有想要接收消息的构件,都必须实现这个接口
    """
    @abstractmethod
    def on_event(self, event_name: str, message):
        """
        统一的接收消息接口方法
        :param event_name: 事件名称
        :param message: 事件携带的数据
        """
        pass


# ---------------------- 消息总线（连接件，单例） ----------------------
class MessageBus:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.listeners: dict[str, list[IMessageListener]] = {}    # key:事件名, value: IMessageListener实现类的对象列表
        return cls._instance

    def subscribe(self, event_name: str, listener: IMessageListener):
        """
               注册监听：传入实现了IMessageListener接口的对象
               总线只认识接口，不关心具体是A/B/C哪个模块
               """
        if event_name not in self.listeners:
            self.listeners[event_name] = []
        self.listeners[event_name].append(listener)

    def publish(self, event_name: str, message):
        """发布事件，调用所有监听者的接口方法 on_event()"""
        if event_name not in self.listeners:
            return
        for listener_obj in self.listeners[event_name]:
            # 调用【接口定义的方法】，这就是多态，自动执行A/B/C/D各自实现
            listener_obj.on_event(event_name, message)


# ---------------------- 四个业务构件：全部实现 IMessageListener 接口 ----------------------
class ModuleA_OrderRecord(IMessageListener):
    """构件A：订单记录，实现IMessageListener接口"""
    def on_event(self, event_name: str, message):
        if event_name == "new_order":
            print(f"[模块A 订单记录] 保存 订单: id={message['order_id']}, customer={message['customer']}")


class ModuleB_RiderDispatch(IMessageListener):
    """构件B：骑手调度，实现IMessageListener接口"""
    def on_event(self, event_name: str, message):
        if event_name == "new_order":
            print(f"[模块B 骑手调度] 匹配 骑手, 地址: {message['address']}")


class ModuleC_MessageNotify(IMessageListener):
    """构件C：消息通知，实现IMessageListener接口"""
    def on_event(self, event_name: str, message):
        if event_name == "new_order":
            print(f"[模块C 消息通知] 发送通知给某某某!")


class ModuleD_StatisticBookkeeping(IMessageListener):
    """构件D：统计记账，实现IMessageListener接口"""
    def on_event(self, event_name: str, message):
        if event_name == "new_order":
            print(f"[模块D 统计记账] 记录 收入: amount={message['amount']} 元")


if __name__ == "__main__":
    # 获取全局唯一消息总线（连接件）
    bus = MessageBus()

    # 实例化4个构件（全部实现IMessageListener接口）
    mod_a = ModuleA_OrderRecord()
    mod_b = ModuleB_RiderDispatch()
    mod_c = ModuleC_MessageNotify()
    mod_d = ModuleD_StatisticBookkeeping()

    # 向总线注册：传入接口实现对象
    bus.subscribe("new_order", mod_a)
    bus.subscribe("new_order", mod_b)
    bus.subscribe("new_order", mod_c)
    bus.subscribe("new_order", mod_d)

    # ========== 修改：手动输入触发 ==========
    print("请输入指令：输入 1 模拟用户下单，其他数字退出程序")
    user_input = input("请输入数字：")

    if user_input == "1":
        print("\n====模拟: 用户下了一笔新订单  ====")
        order_data = {
            "order_id": 2026001,
            "customer": "XPL",
            "address": "几栋几单元",
            "amount": 22.8
        }
        # 发布事件；总线通过 IMessageListener 接口调用各个构件
        bus.publish("new_order", order_data)
    else:
        print("收到非1指令，程序结束")

    # 验证单例
    bus2 = MessageBus()
    print(f"\nVerify singleton: bus is bus2 ? {bus is bus2}")
