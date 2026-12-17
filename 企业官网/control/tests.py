import json

from django.test import Client, TestCase
from django.urls import reverse

from .models import ControlLog, DeviceState


class ControlLogApiTests(TestCase):
    default_texts = [
        '3 号苗床温度偏高，系统已自动开启循环风机',
        '7 号苗床光照不足，补光系统自动开启',
        '批次 B-07 将于 3 天后进入炼苗期，请提前检查水肥',
    ]

    def post_json(self, payload, client=None, **extra):
        return (client or self.client).post(
            reverse('control:logs'),
            data=json.dumps(payload),
            content_type='application/json',
            **extra,
        )

    def test_default_logs_are_seeded_in_display_order(self):
        self.assertEqual(ControlLog.objects.count(), 3)
        response = self.client.get(reverse('control:logs'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['total'], 3)
        self.assertEqual([item['text'] for item in data['items']], self.default_texts)
        self.assertEqual([item['time'] for item in data['items']], ['10:42', '10:15', '09:30'])
        self.assertEqual([item['type'] for item in data['items']], ['auto', 'auto', 'info'])

    def test_public_can_append_single_and_batch_logs(self):
        single = self.post_json({'text': '  手动打开补光灯  ', 'type': 'manual'})
        self.assertEqual(single.status_code, 201)
        item = single.json()['items'][0]
        self.assertEqual(item['text'], '手动打开补光灯')
        self.assertEqual(item['type'], 'manual')
        self.assertRegex(item['time'], r'^\d{2}:\d{2}$')

        batch = self.post_json({'items': [
            {'text': '检测到手动操作，已切换为手动模式', 'type': 'warn'},
            {'text': '补光灯组已关闭', 'type': 'manual'},
        ]})
        self.assertEqual(batch.status_code, 201)
        created = batch.json()['items']
        self.assertEqual(
            [entry['text'] for entry in created],
            ['补光灯组已关闭', '检测到手动操作，已切换为手动模式'],
        )
        self.assertEqual(ControlLog.objects.count(), 6)

        latest = self.client.get(reverse('control:logs'), {'limit': 2}).json()
        self.assertEqual(
            [entry['text'] for entry in latest['items']],
            ['补光灯组已关闭', '检测到手动操作，已切换为手动模式'],
        )
        self.assertEqual(latest['total'], 6)

    def test_append_rejects_invalid_payload(self):
        cases = [
            {'text': '   ', 'type': 'manual'},
            {'text': '测试', 'type': 'unknown'},
            {'text': 'x' * 201, 'type': 'info'},
            {'items': []},
            {'items': 'not-a-list'},
            {'items': [{'text': 'ok', 'type': 'info'}] * 11},
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                response = self.post_json(payload)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.json()['ok'])
        self.assertEqual(ControlLog.objects.count(), 3)

    def test_anonymous_append_requires_csrf_and_defaults_to_manual(self):
        client = Client(enforce_csrf_checks=True)
        payload = json.dumps({'text': '测试日志'})
        blocked = client.post(reverse('control:logs'), data=payload, content_type='application/json')
        self.assertEqual(blocked.status_code, 403)

        self.assertEqual(client.get(reverse('control:logs')).status_code, 200)
        token = client.cookies['csrftoken'].value
        allowed = client.post(
            reverse('control:logs'),
            data=payload,
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN='http://127.0.0.1:5173',
        )
        self.assertEqual(allowed.status_code, 201)
        self.assertEqual(allowed.json()['items'][0]['type'], 'manual')


class DeviceStateApiTests(TestCase):
    defaults = [
        ('light', True),
        ('fan', True),
        ('humid', False),
        ('fert', False),
        ('shade', False),
    ]

    def put_json(self, key, payload, client=None, **extra):
        return (client or self.client).put(
            reverse('control:device-detail', args=[key]),
            data=json.dumps(payload),
            content_type='application/json',
            **extra,
        )

    def test_device_states_are_seeded(self):
        self.assertEqual(DeviceState.objects.count(), 5)
        response = self.client.get(reverse('control:devices'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['total'], 5)
        self.assertEqual([(item['id'], item['on']) for item in data['items']], self.defaults)

    def test_toggle_persists_state_and_writes_log(self):
        response = self.put_json('light', {'on': False})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertTrue(data['changed'])
        self.assertEqual(data['item']['id'], 'light')
        self.assertFalse(data['item']['on'])
        self.assertEqual(data['log']['type'], 'manual')
        self.assertEqual(data['log']['text'], '补光灯组已关闭')
        self.assertFalse(DeviceState.objects.get(device_key='light').is_on)
        self.assertEqual(ControlLog.objects.count(), 4)

        refreshed = self.client.get(reverse('control:devices')).json()
        self.assertFalse(next(item for item in refreshed['items'] if item['id'] == 'light')['on'])

        repeated = self.put_json('light', {'on': False}).json()
        self.assertTrue(repeated['ok'])
        self.assertFalse(repeated['changed'])
        self.assertIsNone(repeated['log'])
        self.assertEqual(ControlLog.objects.count(), 4)

        reopened = self.put_json('humid', {'on': True}).json()
        self.assertTrue(reopened['changed'])
        self.assertTrue(reopened['item']['on'])
        self.assertEqual(reopened['log']['text'], '加湿泵已开启')
        self.assertTrue(DeviceState.objects.get(device_key='humid').is_on)
        self.assertEqual(ControlLog.objects.count(), 5)

    def test_device_update_rejects_invalid_payload_and_unknown_device(self):
        bad_payloads = ({}, {'on': 'true'}, {'on': 1}, {'on': None}, [])
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                response = self.put_json('light', payload)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.json()['ok'])
        missing = self.put_json('unknown', {'on': True})
        self.assertEqual(missing.status_code, 404)
        self.assertTrue(DeviceState.objects.get(device_key='light').is_on)
        self.assertEqual(ControlLog.objects.count(), 3)

    def test_anonymous_device_change_requires_csrf_and_persists(self):
        client = Client(enforce_csrf_checks=True)
        payload = json.dumps({'on': False})
        blocked = client.put(
            reverse('control:device-detail', args=['light']),
            data=payload,
            content_type='application/json',
        )
        self.assertEqual(blocked.status_code, 403)
        self.assertTrue(DeviceState.objects.get(device_key='light').is_on)

        self.assertEqual(client.get(reverse('control:devices')).status_code, 200)
        token = client.cookies['csrftoken'].value
        allowed = client.put(
            reverse('control:device-detail', args=['light']),
            data=payload,
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN='http://127.0.0.1:5173',
        )
        self.assertEqual(allowed.status_code, 200)
        self.assertTrue(allowed.json()['ok'])
        self.assertFalse(DeviceState.objects.get(device_key='light').is_on)
        self.assertTrue(ControlLog.objects.filter(text='补光灯组已关闭').exists())
